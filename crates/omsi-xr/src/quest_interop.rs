// SPDX-License-Identifier: AGPL-3.0-only
//! OpenXR-owned Vulkan selection and wgpu device interoperability for Android.
//! No immersive frame is submitted by this diagnostic.
use anyhow::{Context, Result, anyhow, bail};
use ash::{vk, vk::Handle};
use openxr as xr;
use serde::Serialize;

type Vulkan = wgpu_hal::api::Vulkan;

#[derive(Debug, Serialize, Default)]
pub(crate) struct InteropReport {
    pub status: &'static str,
    pub stage: &'static str,
    pub error: Option<String>,
    pub adapter_name: Option<String>,
    pub queue_family: Option<u32>,
    pub left_rgba: Option<[u8; 4]>,
    pub right_rgba: Option<[u8; 4]>,
    pub same_device_session: bool,
}

/// The instance is kept alive along with the exact adapter selected by OpenXR.
/// wgpu owns Vulkan resources; OpenXR only borrows them when a session is bound.
pub(crate) struct QuestAdapter {
    pub adapter: wgpu::Adapter,
    family: u32,
    _instance: wgpu::Instance,
}

impl QuestAdapter {
    pub(crate) fn new(
        xr_instance: &xr::Instance,
        system: xr::SystemId,
        requirements: xr::vulkan::Requirements,
        android_sdk_version: u32,
    ) -> Result<Self> {
        let version = xr::Version::new(1, 1, 0)
            .max(requirements.min_api_version_supported)
            .min(requirements.max_api_version_supported);
        if version < requirements.min_api_version_supported || version.major() != 1 {
            bail!("unsupported Vulkan version range: {:?}", requirements);
        }
        let vk_version = vk::make_api_version(
            0,
            u32::from(version.major()),
            u32::from(version.minor()),
            version.patch() as u32,
        );
        let flags = wgpu::InstanceFlags::empty();
        unsafe {
            let entry = ash::Entry::load().context("load Vulkan")?;
            if entry.try_enumerate_instance_version()?.unwrap_or(vk::API_VERSION_1_0) < vk_version {
                bail!("Vulkan loader does not support requested version {version}");
            }
            // Ask the pinned wgpu HAL which extensions it expects; the OpenXR
            // runtime can append its own requirements to this creation request.
            let mut extensions =
                wgpu_hal::vulkan::Instance::desired_extensions(&entry, vk_version, flags)
                    .map_err(|e| anyhow!("{e:?}"))?;
            extensions.sort_unstable();
            extensions.dedup();
            let pointers: Vec<_> = extensions.iter().map(|name| name.as_ptr()).collect();
            let app_info = vk::ApplicationInfo::default().api_version(vk_version);
            let create = vk::InstanceCreateInfo::default()
                .application_info(&app_info)
                .enabled_extension_names(&pointers);
            let raw = xr_instance
                .create_vulkan_instance(
                    system,
                    std::mem::transmute(entry.static_fn().get_instance_proc_addr),
                    (&create as *const vk::InstanceCreateInfo<'_>).cast(),
                )
                .context("OpenXR create wgpu-compatible Vulkan instance")?
                .map_err(vk::Result::from_raw)?;
            let raw = ash::Instance::load(entry.static_fn(), vk::Instance::from_raw(raw as _));
            // The HAL uses this callback instead of destroying the raw
            // instance itself. The entry is retained by the HAL.
            let destroy = raw.clone();
            let hal = wgpu_hal::vulkan::Instance::from_raw(
                entry,
                raw,
                vk_version,
                android_sdk_version,
                None,
                extensions,
                flags,
                wgpu::MemoryBudgetThresholds::default(),
                false,
                Some(Box::new(move || destroy.destroy_instance(None))),
            ).map_err(|e| anyhow!("{e:?}")).context("import Vulkan instance into wgpu HAL")?;
            let raw = hal.shared_instance().raw_instance();
            let physical = vk::PhysicalDevice::from_raw(
                xr_instance.vulkan_graphics_device(system, raw.handle().as_raw() as _)? as _,
            );
            if raw.get_physical_device_properties(physical).api_version < vk_version {
                bail!("runtime-selected physical device does not support Vulkan {version}");
            }
            let family = raw.get_physical_device_queue_family_properties(physical)
                .iter()
                .position(|q| q.queue_count > 0 && q.queue_flags.contains(vk::QueueFlags::GRAPHICS))
                .context("no graphics queue for runtime-selected physical device")? as u32;
            let exposed = hal.expose_adapter(physical).context("wgpu cannot expose XR GPU")?;
            let instance = wgpu::Instance::from_hal::<Vulkan>(hal);
            // Crucially, do not call request_adapter, which could pick another GPU.
            let adapter = instance.create_adapter_from_hal::<Vulkan>(exposed);
            Ok(Self { adapter, family, _instance: instance })
        }
    }

    /// Satisfy the renderer's actual device descriptor, using xrCreateVulkanDeviceKHR.
    /// This method can also be supplied to Renderer::open_on_with_device_provider.
    pub(crate) fn open_device(
        &self,
        xr_instance: &xr::Instance,
        system: xr::SystemId,
        desc: &wgpu::DeviceDescriptor<'_>,
    ) -> Result<(wgpu::Device, wgpu::Queue)> {
        if !self.adapter.features().contains(desc.required_features)
            || !desc.required_limits.check_limits(&self.adapter.limits())
        {
            bail!("requested renderer device features or limits are not supported");
        }
        unsafe {
            let hal = self.adapter.as_hal::<Vulkan>().context("not a Vulkan adapter")?;
            let extensions = hal.required_device_extensions(desc.required_features);
            let pointers: Vec<_> = extensions.iter().map(|name| name.as_ptr()).collect();
            let mut features = hal.physical_device_features(&extensions, desc.required_features);
            let priorities = [1.0];
            let queues = [vk::DeviceQueueCreateInfo::default()
                .queue_family_index(self.family)
                .queue_priorities(&priorities)];
            let create = features.add_to_device_create(
                vk::DeviceCreateInfo::default()
                    .queue_create_infos(&queues)
                    .enabled_extension_names(&pointers),
            );
            let shared = hal.shared_instance();
            let raw = xr_instance.create_vulkan_device(
                system,
                std::mem::transmute(shared.entry().static_fn().get_instance_proc_addr),
                hal.raw_physical_device().as_raw() as _,
                (&create as *const vk::DeviceCreateInfo<'_>).cast(),
            ).context("OpenXR create renderer Vulkan device")?
                .map_err(vk::Result::from_raw)?;
            let raw = ash::Device::load(
                shared.raw_instance().fp_v1_0(),
                vk::Device::from_raw(raw as _),
            );
            let destroy = raw.clone();
            // The drop callback covers failure after the HAL takes ownership,
            // as well as normal teardown. No other owner destroys this device.
            let open = hal.device_from_raw(
                raw,
                Some(Box::new(move || destroy.destroy_device(None))),
                &extensions,
                desc.required_features,
                &desc.required_limits,
                &desc.memory_hints,
                self.family,
                0,
            ).map_err(|e| anyhow!("{e:?}")).context("import Vulkan device into wgpu HAL")?;
            drop(hal);
            self.adapter.create_device_from_hal::<Vulkan>(open, desc)
                .context("import renderer device into wgpu")
        }
    }

    /// The caller must keep both wgpu device and queue alive until all XR
    /// session/swapchain/frame handles have been destroyed.
    pub(crate) fn binding(&self, device: &wgpu::Device) -> Result<xr::vulkan::SessionCreateInfo> {
        unsafe {
            let hal = device.as_hal::<Vulkan>().context("not a Vulkan device")?;
            let adapter = self.adapter.as_hal::<Vulkan>().context("not a Vulkan adapter")?;
            if hal.raw_physical_device() != adapter.raw_physical_device()
                || hal.shared_instance().raw_instance().handle()
                    != adapter.shared_instance().raw_instance().handle()
                || hal.queue_family_index() != self.family
                || hal.queue_index() != 0
            {
                bail!("wgpu device does not match the selected XR adapter and queue");
            }
            Ok(xr::vulkan::SessionCreateInfo {
                instance: hal.shared_instance().raw_instance().handle().as_raw() as _,
                physical_device: hal.raw_physical_device().as_raw() as _,
                device: hal.raw_device().handle().as_raw() as _,
                queue_family_index: self.family,
                queue_index: 0,
            })
        }
    }
}

pub(crate) fn check(
    xr_instance: &xr::Instance,
    system: xr::SystemId,
    requirements: xr::vulkan::Requirements,
    sdk: u32,
) -> InteropReport {
    let mut report = InteropReport { status: "failed", ..Default::default() };
    let result = check_inner(xr_instance, system, requirements, sdk, &mut report);
    if let Err(error) = result {
        log::warn!("Quest renderer interop at {}: {error:#}", report.stage);
        report.error = Some(format!("{error:#}"));
    } else {
        report.status = "render_readback_and_session_created";
        report.stage = "complete";
    }
    report
}

fn check_inner(
    xr_instance: &xr::Instance,
    system: xr::SystemId,
    requirements: xr::vulkan::Requirements,
    sdk: u32,
    report: &mut InteropReport,
) -> Result<()> {
    report.stage = "runtime_wgpu_adapter";
    let context = QuestAdapter::new(xr_instance, system, requirements, sdk)?;
    report.adapter_name = Some(context.adapter.get_info().name);
    report.queue_family = Some(context.family);
    report.stage = "runtime_wgpu_device";
    let limits = wgpu::Limits::downlevel_defaults().using_resolution(context.adapter.limits());
    let desc = wgpu::DeviceDescriptor {
        label: Some("Quest XR renderer interop smoke test"),
        required_limits: limits,
        memory_hints: wgpu::MemoryHints::MemoryUsage,
        ..Default::default()
    };
    let (device, queue) = context.open_device(xr_instance, system, &desc)?;
    report.stage = "offscreen_stereo_render";
    let [left, right] = render_readback(&device, &queue)?;
    report.left_rgba = Some(left);
    report.right_rgba = Some(right);
    report.stage = "same_device_xr_session";
    let binding = context.binding(&device)?;
    // The device and queue outlive every XR handle declared here.
    let (_session, _waiter, _stream) = unsafe {
        xr_instance.create_session::<xr::Vulkan>(system, &binding)
    }.context("bind XR session to the same wgpu device")?;
    report.same_device_session = true;
    Ok(())
}

fn render_readback(device: &wgpu::Device, queue: &wgpu::Queue) -> Result<[[u8; 4]; 2]> {
    let validation = device.push_error_scope(wgpu::ErrorFilter::Validation);
    let internal = device.push_error_scope(wgpu::ErrorFilter::Internal);
    let oom = device.push_error_scope(wgpu::ErrorFilter::OutOfMemory);
    let result = render_readback_inner(device, queue);
    for scope in [oom, internal, validation] {
        if let Some(error) = pollster::block_on(scope.pop()) {
            bail!("wgpu render diagnostic: {error}");
        }
    }
    result
}

fn render_readback_inner(device: &wgpu::Device, queue: &wgpu::Queue) -> Result<[[u8; 4]; 2]> {
    // All images are app-owned, not XR swapchain images. We verify separate
    // left/right render targets without acquiring or presenting headset frames.
    const SIDE: u32 = 8;
    const STRIDE: u32 = 256;
    let size = wgpu::Extent3d { width: SIDE, height: SIDE, depth_or_array_layers: 2 };
    let texture = device.create_texture(&wgpu::TextureDescriptor {
        label: Some("Quest two-eye diagnostic"),
        size,
        mip_level_count: 1,
        sample_count: 1,
        dimension: wgpu::TextureDimension::D2,
        format: wgpu::TextureFormat::Rgba8Unorm,
        usage: wgpu::TextureUsages::RENDER_ATTACHMENT | wgpu::TextureUsages::COPY_SRC,
        view_formats: &[],
    });
    let buffer = device.create_buffer(&wgpu::BufferDescriptor {
        label: Some("Quest two-eye readback"),
        size: u64::from(STRIDE * SIDE * 2),
        usage: wgpu::BufferUsages::COPY_DST | wgpu::BufferUsages::MAP_READ,
        mapped_at_creation: false,
    });
    let mut encoder = device.create_command_encoder(&Default::default());
    for (layer, color) in [
        wgpu::Color { r: 1.0, g: 0.0, b: 0.0, a: 1.0 },
        wgpu::Color { r: 0.0, g: 1.0, b: 0.0, a: 1.0 },
    ].into_iter().enumerate() {
        let view = texture.create_view(&wgpu::TextureViewDescriptor {
            dimension: Some(wgpu::TextureViewDimension::D2),
            base_array_layer: layer as u32,
            array_layer_count: Some(1),
            ..Default::default()
        });
        let _pass = encoder.begin_render_pass(&wgpu::RenderPassDescriptor {
            label: Some("Quest eye clear pass"),
            color_attachments: &[Some(wgpu::RenderPassColorAttachment {
                view: &view,
                resolve_target: None,
                depth_slice: None,
                ops: wgpu::Operations {
                    load: wgpu::LoadOp::Clear(color),
                    store: wgpu::StoreOp::Store,
                },
            })],
            ..Default::default()
        });
    }
    encoder.copy_texture_to_buffer(
        wgpu::TexelCopyTextureInfo {
            texture: &texture, mip_level: 0, origin: wgpu::Origin3d::ZERO,
            aspect: wgpu::TextureAspect::All,
        },
        wgpu::TexelCopyBufferInfo {
            buffer: &buffer,
            layout: wgpu::TexelCopyBufferLayout {
                offset: 0, bytes_per_row: Some(STRIDE), rows_per_image: Some(SIDE),
            },
        },
        size,
    );
    let submission = queue.submit([encoder.finish()]);
    let slice = buffer.slice(..);
    let (tx, rx) = std::sync::mpsc::channel();
    slice.map_async(wgpu::MapMode::Read, move |r| { let _ = tx.send(r); });
    device.poll(wgpu::PollType::Wait {
        submission_index: Some(submission),
        timeout: Some(std::time::Duration::from_secs(10)),
    }).map_err(|e| anyhow!("GPU wait: {e:?}"))?;
    rx.recv_timeout(std::time::Duration::from_secs(2))?
        .map_err(|e| anyhow!("readback: {e:?}"))?;
    let mapped = slice.get_mapped_range();
    let expected = [[255, 0, 0, 255], [0, 255, 0, 255]];
    // Verify every pixel, ignoring row padding.
    for layer in 0..2 {
        for row in 0..SIDE as usize {
            let offset = (layer * SIDE as usize + row) * STRIDE as usize;
            if mapped[offset..offset + SIDE as usize * 4]
                .chunks_exact(4).any(|pixel| pixel != expected[layer].as_slice()) {
                bail!("offscreen eye {layer} has unexpected pixel data");
            }
        }
    }
    drop(mapped);
    buffer.unmap();
    Ok(expected)
}
