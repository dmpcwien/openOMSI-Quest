// SPDX-License-Identifier: AGPL-3.0-only
struct Eye { view_projection: mat4x4<f32>, }
@group(0) @binding(0) var<uniform> eye: Eye;
struct Out { @builtin(position) clip: vec4<f32>, @location(0) color: vec3<f32>, }
@vertex fn vs_main(@builtin(vertex_index) index: u32) -> Out {
    var p: vec3<f32>;
    var color = vec3<f32>(0.18, 0.33, 0.40);
    let endpoint = index % 2u;
    if index < 22u {
        let x = f32(index / 2u) * 0.5 - 2.5;
        p = vec3<f32>(x, -1.2, select(-6.0, -0.5, endpoint == 1u));
    } else if index < 44u {
        let z = -0.5 - f32((index - 22u) / 2u) * 0.55;
        p = vec3<f32>(select(-2.5, 2.5, endpoint == 1u), -1.2, z);
    } else {
        let points = array<vec3<f32>, 8>(
            vec3<f32>(-0.45,-0.45,-2.05), vec3<f32>(0.45,-0.45,-2.05),
            vec3<f32>(0.45,0.45,-2.05), vec3<f32>(-0.45,0.45,-2.05),
            vec3<f32>(-0.45,-0.45,-2.95), vec3<f32>(0.45,-0.45,-2.95),
            vec3<f32>(0.45,0.45,-2.95), vec3<f32>(-0.45,0.45,-2.95)
        );
        let edges = array<u32, 24>(0u,1u,1u,2u,2u,3u,3u,0u,4u,5u,5u,6u,6u,7u,7u,4u,0u,4u,1u,5u,2u,6u,3u,7u);
        p = points[edges[index - 44u]];
        color = vec3<f32>(0.18, 0.85, 0.70);
    }
    return Out(eye.view_projection * vec4<f32>(p, 1.0), color);
}
@fragment fn fs_main(input: Out) -> @location(0) vec4<f32> {
    return vec4<f32>(input.color, 1.0);
}
