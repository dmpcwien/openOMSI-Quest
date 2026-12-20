//! Platform-independent headset camera math shared by the Windows and future Android XR backends.
//! No loader, graphics device, or swapchain ownership lives in this module.
use glam::{DVec3, Mat4, Quat, Vec3};
use omsi_render::Camera;

#[derive(Clone, Copy, Debug)]
pub struct EyeFov {
    pub angle_left: f32,
    pub angle_right: f32,
    pub angle_up: f32,
    pub angle_down: f32,
}

pub fn initial_yaw_rotation(rotation: Quat) -> Quat {
    let forward = rotation * Vec3::NEG_Z;
    let horizontal = Vec3::new(forward.x, 0.0, forward.z).normalize_or_zero();
    if horizontal == Vec3::ZERO {
        Quat::IDENTITY
    } else {
        Quat::from_rotation_y((-horizontal.x).atan2(-horizontal.z))
    }
}

pub fn eye_camera(base: &Camera, position: Vec3, rotation: Quat, fov: EyeFov) -> Camera {
    let right = base.right().normalize_or(Vec3::X);
    // The headset-to-world transform must be rigid. Camera::up() returns world
    // up for a level roll, even if the bus camera is pitched on a slope; that
    // vector is then not perpendicular to its forward direction.
    let up = right.cross(base.forward()).normalize_or(Vec3::Y);
    let back = -base.forward();
    let to_world = |v: Vec3| right * v.x + up * v.y + back * v.z;
    let forward = to_world(rotation * Vec3::NEG_Z).normalize();
    let eye_up = to_world(rotation * Vec3::Y).normalize();
    let level_right = Vec3::new(forward.y, -forward.x, 0.0).normalize_or_zero();
    let level_up = level_right.cross(forward);
    Camera {
        position: base.position + DVec3::from(to_world(position)),
        yaw: forward.x.atan2(forward.y).to_degrees(),
        pitch: forward.z.asin().to_degrees(),
        roll: eye_up
            .dot(level_right)
            .atan2(eye_up.dot(level_up))
            .to_degrees(),
        fov_deg: (fov.angle_up - fov.angle_down).to_degrees(),
        ..*base
    }
}

pub fn eye_projection(fov: EyeFov, near: f32, far: f32) -> Mat4 {
    let left = fov.angle_left.tan();
    let right = fov.angle_right.tan();
    let bottom = fov.angle_down.tan();
    let top = fov.angle_up.tan();
    let depth = far - near;
    Mat4::from_cols_array(&[
        2.0 / (right - left),
        0.0,
        0.0,
        0.0,
        0.0,
        2.0 / (top - bottom),
        0.0,
        0.0,
        (right + left) / (right - left),
        (top + bottom) / (top - bottom),
        near / depth,
        -1.0,
        0.0,
        0.0,
        near * far / depth,
        0.0,
    ])
}

pub fn zoom_eye_position(eye: Vec3, center: Vec3, zoom: f32) -> Vec3 {
    center + (eye - center) / zoom
}

pub fn zoom_projection(mut projection: Mat4, zoom: f32) -> Mat4 {
    projection.x_axis.x *= zoom;
    projection.y_axis.y *= zoom;
    projection
}


#[cfg(test)]
mod tests {
    use super::*;

    fn base() -> Camera {
        Camera {
            position: DVec3::new(1_000_000.0, 2_000_000.0, 3.0),
            yaw: 0.0,
            pitch: 0.0,
            roll: 0.0,
            fov_deg: 80.0,
            near: 0.05,
            far: 1000.0,
        }
    }

    fn fov() -> EyeFov {
        EyeFov {
            angle_left: -0.9,
            angle_right: 0.8,
            angle_up: 0.7,
            angle_down: -0.8,
        }
    }

    #[test]
    fn eye_positions_remain_separated_in_large_world_coordinates() {
        let base = base();
        let left = eye_camera(&base, Vec3::new(-0.032, 0.0, 0.0), Quat::IDENTITY, fov());
        let right = eye_camera(&base, Vec3::new(0.032, 0.0, 0.0), Quat::IDENTITY, fov());
        assert!(((right.position - left.position).x - 0.064).abs() < 1e-6);
        assert!((left.forward() - Vec3::Y).length() < 1e-5);
        assert!((right.forward() - Vec3::Y).length() < 1e-5);
    }

    #[test]
    fn asymmetric_projection_maps_each_edge_and_reverses_depth() {
        let fov = fov();
        let projection = eye_projection(fov, 0.05, 1000.0);
        let ndc = |point: Vec3| {
            let clip = projection * point.extend(1.0);
            clip.truncate() / clip.w
        };
        assert!((ndc(Vec3::new(fov.angle_left.tan(), 0.0, -1.0)).x + 1.0).abs() < 1e-5);
        assert!((ndc(Vec3::new(fov.angle_right.tan(), 0.0, -1.0)).x - 1.0).abs() < 1e-5);
        assert!((ndc(Vec3::new(0.0, fov.angle_up.tan(), -1.0)).y - 1.0).abs() < 1e-5);
        assert!((ndc(Vec3::new(0.0, fov.angle_down.tan(), -1.0)).y + 1.0).abs() < 1e-5);
        assert!((ndc(Vec3::new(0.0, 0.0, -0.05)).z - 1.0).abs() < 1e-5);
        assert!(ndc(Vec3::new(0.0, 0.0, -1000.0)).z.abs() < 1e-5);
    }

    #[test]
    fn recenter_keeps_the_driver_looking_in_the_bus_direction() {
        let mut base = base();
        base.yaw = 90.0;
        let head = Quat::from_rotation_y(0.6);
        let relative = initial_yaw_rotation(head).inverse() * head;
        let camera = eye_camera(&base, Vec3::ZERO, relative, fov());
        assert!((camera.forward() - base.forward()).length() < 1e-5);
    }
}
