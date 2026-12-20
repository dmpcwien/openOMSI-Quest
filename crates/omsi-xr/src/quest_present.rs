// SPDX-License-Identifier: AGPL-3.0-only
//! Immersive projection diagnostic: real OpenXR images, no OMSI assets.
use anyhow::{Context, Result, anyhow, bail};
use ash::{vk, vk::Handle};
use glam::{Mat4, Quat, Vec3};
use openxr as xr;
use serde::Serialize;
use std::{ffi::c_void, time::{Duration, Instant}};
use crate::{quest_interop::QuestAdapter, stereo::{EyeFov, eye_projection, initial_yaw_rotation}};
type Vulkan = wgpu_hal::api::Vulkan;
const VIEW: xr::ViewConfigurationType = xr::ViewConfigurationType::PRIMARY_STEREO;

#[derive(Debug, Default, Serialize)]
pub struct PresentReport {
    pub stage: &'static str,
    pub status: &'static str,
    pub error: Option<String>,
    pub runtime: Option<String>,
    pub headset: Option<String>,
    pub adapter: Option<String>,
    pub eye_width: u32,
    pub eye_height: u32,
    pub submitted_stereo_frames: u64,
    pub valid_pose_frames: u64,
    pub last_head_position_m: Option<[f32; 3]>,
    pub last_head_orientation_xyzw: Option<[f32; 4]>,
    pub session_state: String,
    pub actual_game_rendering: bool,
}

/// Run on the NativeActivity thread; poll_android returns false on Destroy.
/// # Safety
/// Both JNI pointers must belong to the same live Android activity.
pub unsafe fn run(
    vm: *mut c_void, activity: *mut c_void, sdk: u32,
    mut poll_android: impl FnMut(Duration) -> bool,
    mut on_report: impl FnMut(&PresentReport),
) {
    let mut report = PresentReport { stage: "loader", status: "starting", ..Default::default() };
    on_report(&report);
    let result = run_inner(vm, activity, sdk, &mut poll_android, &mut on_report, &mut report);
    if let Err(error) = result {
        report.status = "failed";
        report.error = Some(format!("{error:#}"));
        log::error!("Quest projection {}: {error:#}", report.stage);
    } else {
        report.status = if report.submitted_stereo_frames > 0 { "stereo_frames_submitted" } else { "closed_without_stereo_frame" };
        report.stage = "closed";
    }
    on_report(&report);
}

fn run_inner(
    vm: *mut c_void, activity: *mut c_void, sdk: u32,
    poll_android: &mut impl FnMut(Duration) -> bool,
    on_report: &mut impl FnMut(&PresentReport),
    report: &mut PresentReport,
) -> Result<()> {
    if vm.is_null() || activity.is_null() { bail!("missing Android VM or activity"); }
    let platform = unsafe { xr::AndroidPlatformInfo::new(vm.cast(), activity.cast()) };
    let entry = xr::Entry::linked(&platform).context("initialize Android OpenXR loader")?;
    let available = entry.enumerate_extensions()?;
    if !available.khr_android_create_instance || !available.khr_vulkan_enable2 {
        bail!("runtime lacks necessary Android Vulkan OpenXR extensions");
    }
    let mut extensions = xr::ExtensionSet::default();
    extensions.khr_android_create_instance = true;
    extensions.khr_vulkan_enable2 = true;
    let instance = entry.create_instance(&xr::ApplicationInfo {
        application_name: "openOMSI Quest Projection",
        application_version: 1,
        engine_name: "openOMSI",
        engine_version: 1,
        api_version: xr::Version::new(1, 0, 0),
    }, &extensions, &[], &platform)?;
    report.runtime = Some(instance.properties()?.runtime_name);
    let system = instance.system(xr::FormFactor::HEAD_MOUNTED_DISPLAY)?;
    report.headset = Some(instance.system_properties(system)?.system_name);
    let req = instance.graphics_requirements::<xr::Vulkan>(system)?;
    report.stage = "shared_vulkan_device";
    on_report(report);
    let context = QuestAdapter::new(&instance, system, req, sdk)?;
    report.adapter = Some(context.adapter.get_info().name);
    let desc = wgpu::DeviceDescriptor {
        label: Some("Quest projection diagnostic"),
        required_limits: wgpu::Limits::downlevel_defaults().using_resolution(context.adapter.limits()),
        memory_hints: wgpu::MemoryHints::MemoryUsage,
        ..Default::default()
    };
    let (device, queue) = context.open_device(&instance, system, &desc)?;
    report.stage = "session";
    on_report(report);
    let binding = context.binding(&device)?;
    let (session, mut waiter, mut stream) = unsafe {
        instance.create_session::<xr::Vulkan>(system, &binding)
    }.context("create immersive XR session")?;
    let space = session.create_reference_space(xr::ReferenceSpaceType::LOCAL, xr::Posef::IDENTITY)?;
    let modes = instance.enumerate_environment_blend_modes(system, VIEW)?;
    let blend = if modes.contains(&xr::EnvironmentBlendMode::OPAQUE) {
        xr::EnvironmentBlendMode::OPAQUE
    } else { *modes.first().context("no environment blend mode")? };
    let views = instance.enumerate_view_configuration_views(system, VIEW)?;
    if views.len() != 2 { bail!("expected two stereo views"); }
    let limit = device.limits().max_texture_dimension_2d.min(1536);
    let width = views.iter().map(|v| ((v.recommended_image_rect_width as f32 * 0.75) as u32)
        .min(v.max_image_rect_width)).min().unwrap_or(0).min(limit);
    let height = views.iter().map(|v| ((v.recommended_image_rect_height as f32 * 0.75) as u32)
        .min(v.max_image_rect_height)).min().unwrap_or(0).min(limit);
    if width == 0 || height == 0 { bail!("invalid XR eye dimensions"); }
    report.eye_width = width;
    report.eye_height = height;
    report.stage = "swapchain";
    on_report(report);
    let supported = session.enumerate_swapchain_formats()?;
    let (format, vk_format) = [
        (wgpu::TextureFormat::Rgba8UnormSrgb, vk::Format::R8G8B8A8_SRGB),
        (wgpu::TextureFormat::Bgra8UnormSrgb, vk::Format::B8G8R8A8_SRGB),
        (wgpu::TextureFormat::Rgba8Unorm, vk::Format::R8G8B8A8_UNORM),
        (wgpu::TextureFormat::Bgra8Unorm, vk::Format::B8G8R8A8_UNORM),
    ].into_iter().find(|(f, v)| supported.contains(&(v.as_raw() as _)) &&
        context.adapter.get_texture_format_features(*f).allowed_usages.contains(wgpu::TextureUsages::RENDER_ATTACHMENT))
        .context("no compatible swapchain color format")?;
    let mut swapchain = session.create_swapchain(&xr::SwapchainCreateInfo {
        create_flags: xr::SwapchainCreateFlags::EMPTY,
        usage_flags: xr::SwapchainUsageFlags::COLOR_ATTACHMENT,
        format: vk_format.as_raw() as _,
        sample_count: 1,
        width, height, face_count: 1, array_size: 2, mip_count: 1,
    }).context("create immersive stereo swapchain")?;
    let setup_errors = device.push_error_scope(wgpu::ErrorFilter::Validation);
    let images = import_images(&device, &swapchain, width, height, format)?;
    let scene = Scene::new(&device, format);
    if let Some(error) = pollster::block_on(setup_errors.pop()) { bail!("XR image or pipeline validation: {error}"); }

    report.stage = "wait_for_ready";
    report.status = "waiting_for_headset";
    on_report(report);
    let mut events = xr::EventDataBuffer::new();
    let mut running = false;
    let mut origin = None;
    let mut deadline = Some(Instant::now() + Duration::from_secs(30));
    let rect = xr::Rect2Di {
        offset: xr::Offset2Di { x: 0, y: 0 },
        extent: xr::Extent2Di { width: width as i32, height: height as i32 },
    };

    let result = (|| -> Result<()> {
        loop {
            if !poll_android(if running { Duration::ZERO } else { Duration::from_millis(30) }) {
                break;
            }
            while let Some(event) = instance.poll_event(&mut events)? {
                match event {
                    xr::Event::SessionStateChanged(change) => {
                        let state = change.state();
                        report.session_state = format!("{state:?}");
                        match state {
                            xr::SessionState::READY if !running => {
                                session.begin(VIEW)?;
                                running = true;
                                deadline = Some(Instant::now() + Duration::from_secs(60));
                            }
                            xr::SessionState::STOPPING if running => {
                                session.end()?;
                                running = false;
                                deadline = None;
                            }
                            xr::SessionState::EXITING | xr::SessionState::LOSS_PENDING => return Ok(()),
                            _ => {}
                        }
                        on_report(report);
                    }
                    xr::Event::InstanceLossPending(_) => return Ok(()),
                    _ => {}
                }
            }
            if report.submitted_stereo_frames == 0 && deadline.is_some_and(|d| Instant::now() > d) {
                bail!("runtime did not supply an immersive stereo frame within startup timeout");
            }
            if !running { continue; }
            let frame = waiter.wait()?;
            stream.begin()?;
            if !frame.should_render {
                stream.end(frame.predicted_display_time, blend, &[])?;
                continue;
            }

            report.stage = "locate_eye_poses";
            let (flags, eyes) = match session.locate_views(VIEW, frame.predicted_display_time, &space) {
                Ok(v) => v,
                Err(e) => {
                    let _ = stream.end(frame.predicted_display_time, blend, &[]);
                    return Err(e.into());
                }
            };
            let valid = xr::ViewStateFlags::POSITION_VALID | xr::ViewStateFlags::ORIENTATION_VALID;
            if eyes.len() != 2 || !flags.contains(valid) {
                stream.end(frame.predicted_display_time, blend, &[])?;
                continue;
            }
            let head = (position(eyes[0].pose) + position(eyes[1].pose)) * 0.5;
            let rot = rotation(eyes[0].pose);
            if !head.is_finite() || !rot.is_finite() {
                stream.end(frame.predicted_display_time, blend, &[])?;
                continue;
            }
            report.valid_pose_frames += 1;
            report.last_head_position_m = Some(head.to_array());
            report.last_head_orientation_xyzw = Some(rot.to_array());
            let scene_origin = *origin.get_or_insert_with(||
                Mat4::from_rotation_translation(initial_yaw_rotation(rot), head));

            report.stage = "draw_xr_images";
            let draw_result = (|| -> Result<()> {
                let index = swapchain.acquire_image()? as usize;
                swapchain.wait_image(xr::Duration::INFINITE)?;
                let target = images.get(index).context("invalid XR swapchain image index")?;
                let matrices = [0, 1].map(|eye| {
                    let v = eyes[eye];
                    let f = EyeFov { angle_left: v.fov.angle_left, angle_right: v.fov.angle_right,
                        angle_up: v.fov.angle_up, angle_down: v.fov.angle_down };
                    eye_projection(f, 0.05, 100.0)
                        * Mat4::from_rotation_translation(rotation(v.pose), position(v.pose)).inverse()
                        * scene_origin
                });
                scene.draw(&device, &queue, target, matrices)?;
                swapchain.release_image()?;
                Ok(())
            })();
            if let Err(error) = draw_result {
                let _ = stream.end(frame.predicted_display_time, blend, &[]);
                return Err(error);
            }
            report.stage = "submit_projection";
            let projection_views = [0, 1].map(|eye| {
                xr::CompositionLayerProjectionView::new()
                    .pose(eyes[eye].pose).fov(eyes[eye].fov)
                    .sub_image(xr::SwapchainSubImage::new()
                        .swapchain(&swapchain).image_array_index(eye as u32).image_rect(rect))
            });
            let projection = xr::CompositionLayerProjection::new().space(&space).views(&projection_views);
            stream.end(frame.predicted_display_time, blend, &[&projection])?;
            report.submitted_stereo_frames += 1;
            report.status = "stereo_frames_submitted";
            if report.submitted_stereo_frames == 1 || report.submitted_stereo_frames % 120 == 0 {
                on_report(report);
            }
        }
        Ok(())
    })();
    drop(scene);
    drop(images);
    let _ = device.poll(wgpu::PollType::Wait { submission_index: None, timeout: None });
    drop(swapchain);
    result
}

fn position(pose: xr::Posef) -> Vec3 { Vec3::new(pose.position.x, pose.position.y, pose.position.z) }
fn rotation(pose: xr::Posef) -> Quat {
    Quat::from_xyzw(pose.orientation.x, pose.orientation.y, pose.orientation.z, pose.orientation.w).normalize()
}

struct Target {
    views: [wgpu::TextureView; 2],
    _texture: wgpu::Texture,
}

fn import_images(device: &wgpu::Device, chain: &xr::Swapchain<xr::Vulkan>,
    width: u32, height: u32, format: wgpu::TextureFormat) -> Result<Vec<Target>> {
    let size = wgpu::Extent3d { width, height, depth_or_array_layers: 2 };
    let desc = wgpu::TextureDescriptor {
        label: Some("OpenXR borrowed stereo image"), size, mip_level_count: 1,
        sample_count: 1, dimension: wgpu::TextureDimension::D2, format,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT, view_formats: &[],
    };
    let hal_desc = wgpu_hal::TextureDescriptor {
        label: desc.label, size, mip_level_count: 1, sample_count: 1,
        dimension: desc.dimension, format, usage: wgpu::TextureUses::COLOR_TARGET,
        memory_flags: wgpu_hal::MemoryFlags::empty(), view_formats: Vec::new(),
    };
    let raw_images = chain.enumerate_images()?;
    if raw_images.is_empty() || raw_images.iter().any(|&i| i == 0) { bail!("no XR images"); }
    let mut targets = Vec::with_capacity(raw_images.len());
    for image in raw_images {
        let hal_texture = unsafe {
            let hal = device.as_hal::<Vulkan>().context("device is not Vulkan")?;
            // Borrow runtime-owned memory and prevent wgpu from destroying it.
            hal.texture_from_raw(vk::Image::from_raw(image as _), &hal_desc,
                Some(Box::new(|| {})), wgpu_hal::vulkan::TextureMemory::External)
        };
        // OpenXR hands over COLOR_ATTACHMENT_OPTIMAL; the render pass clears
        // both layers and releases them in that same layout.
        let texture = unsafe { device.create_texture_from_hal_with_uses::<Vulkan>(
            hal_texture, &desc, wgpu::TextureUses::COLOR_TARGET) };
        let views = [0, 1].map(|layer| texture.create_view(&wgpu::TextureViewDescriptor {
            dimension: Some(wgpu::TextureViewDimension::D2),
            base_array_layer: layer, array_layer_count: Some(1), ..Default::default()
        }));
        targets.push(Target { views, _texture: texture });
    }
    Ok(targets)
}

struct Scene {
    pipeline: wgpu::RenderPipeline,
    uniforms: [wgpu::Buffer; 2],
    bindings: [wgpu::BindGroup; 2],
}
impl Scene {
    fn new(device: &wgpu::Device, format: wgpu::TextureFormat) -> Self {
        let shader = device.create_shader_module(wgpu::ShaderModuleDescriptor {
            label: Some("World-locked grid test"),
            source: wgpu::ShaderSource::Wgsl(include_str!("quest_present.wgsl").into()),
        });
        let pipeline = device.create_render_pipeline(&wgpu::RenderPipelineDescriptor {
            label: Some("World-locked wireframe"), layout: None,
            vertex: wgpu::VertexState { module: &shader, entry_point: Some("vs_main"),
                compilation_options: Default::default(), buffers: &[] },
            primitive: wgpu::PrimitiveState { topology: wgpu::PrimitiveTopology::LineList, ..Default::default() },
            depth_stencil: None, multisample: Default::default(),
            fragment: Some(wgpu::FragmentState { module: &shader, entry_point: Some("fs_main"),
                compilation_options: Default::default(), targets: &[Some(wgpu::ColorTargetState {
                format, blend: None, write_mask: wgpu::ColorWrites::ALL })] }),
            multiview_mask: None, cache: None,
        });
        let layout = pipeline.get_bind_group_layout(0);
        let uniforms = [0, 1].map(|_| device.create_buffer(&wgpu::BufferDescriptor {
            label: Some("XR eye view-projection"), size: 64,
            usage: wgpu::BufferUsages::UNIFORM | wgpu::BufferUsages::COPY_DST,
            mapped_at_creation: false,
        }));
        let bindings = [0, 1].map(|eye| device.create_bind_group(&wgpu::BindGroupDescriptor {
            label: Some("XR eye bindings"), layout: &layout,
            entries: &[wgpu::BindGroupEntry { binding: 0, resource: uniforms[eye].as_entire_binding() }],
        }));
        Self { pipeline, uniforms, bindings }
    }

    fn draw(&self, device: &wgpu::Device, queue: &wgpu::Queue,
        target: &Target, matrices: [Mat4; 2]) -> Result<()> {
        let errors = device.push_error_scope(wgpu::ErrorFilter::Validation);
        let mut encoder = device.create_command_encoder(&Default::default());
        for eye in 0..2 {
            let bytes: Vec<u8> = matrices[eye].to_cols_array().into_iter()
                .flat_map(f32::to_le_bytes).collect();
            queue.write_buffer(&self.uniforms[eye], 0, &bytes);
            let mut pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
                label: Some("Immersive eye"),
                color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                    view: &target.views[eye], resolve_target: None, depth_slice: None,
                    ops: wgpu::Operations { load: wgpu::LoadOp::Clear(wgpu::Color {
                        r: 0.025, g: 0.032, b: 0.045, a: 1.0 }), store: wgpu::StoreOp::Store },
                })], ..Default::default()
            });
            pass.set_pipeline(&self.pipeline);
            pass.set_bind_group(0, &self.bindings[eye], &[]);
            pass.draw(0..68, 0..1);
        }
        let submission = queue.submit([encoder.finish()]);
        device.poll(wgpu::PollType::Wait { submission_index: Some(submission), timeout: None })
            .map_err(|e| anyhow!("XR GPU wait: {e:?}"))?;
        if let Some(error) = pollster::block_on(errors.pop()) { bail!("XR draw validation: {error}"); }
        Ok(())
    }
}
