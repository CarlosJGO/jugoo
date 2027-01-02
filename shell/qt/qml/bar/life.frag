#version 440
// The resting cat as a puppet: up to eight soft regions of its picture, each one moved,
// turned or squashed a little around its own pivot (CatLife.qml). Compiled with:
//   /usr/lib/qt6/bin/qsb --qt6 --qsbversion 64 -o life.frag.qsb life.frag
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec2 size;      // of the item, in px
    vec2 origin;    // where the drawing starts, in px
    float unit;     // px of one unit of the drawing: 360 wide, with the floor at 207
    // Columns: region (centre, radii) · pivot and shift · turn, scale and light · hardness of the
    // edge and colour of the lid. With a lid it is an eye, and its turn is how closed it is.
    mat4 j0; mat4 j1; mat4 j2; mat4 j3; mat4 j4; mat4 j5; mat4 j6; mat4 j7;
};
layout(binding = 1) uniform sampler2D source;

// Where what is seen at `p` comes from, and how much brighter it is.
vec3 pull(mat4 m, vec2 p) {
    if (m[0].z <= 0.0) return vec3(0.0);
    float near = 1.0 - smoothstep(m[3].x, 1.0, length((p - m[0].xy) / m[0].zw));
    if (near <= 0.0) return vec3(0.0);
    vec2 r = p - m[1].xy - m[1].zw;
    float turn = m[3].yzw == vec3(0.0) ? m[2].x : 0.0, c = cos(turn), s = sin(turn);
    r = vec2(c * r.x + s * r.y, c * r.y - s * r.x) / m[2].yz;
    return near * vec3(r + m[1].xy - p, m[2].w);
}
// The lid comes down over the eye, an arc with its line of lashes. `p`: in the drawing as it is.
vec4 lid(mat4 m, vec2 p, vec4 color) {
    if (m[3].yzw == vec3(0.0) || m[2].x <= 0.02) return color;
    vec2 r = (p - m[0].xy) / (m[0].zw / 1.5);       // the region is half as big again as the eye
    float edge = (1.55 * m[2].x - 1.0) * sqrt(max(0.0, 1.0 - r.x * r.x));
    float soft = 2.0 * 1.5 / m[0].w, line = 5.0 * 1.5 / m[0].w;
    float shut = max(1.0 - smoothstep(edge - soft, edge + soft, r.y), smoothstep(0.75, 1.0, m[2].x));
    float lash = 1.0 - smoothstep(line * 0.5, line * 0.5 + soft, abs(r.y - edge));
    float inside = 1.0 - smoothstep(0.92, 1.08, length(r));
    return mix(color, vec4(mix(m[3].yzw, vec3(0.07, 0.04, 0.08), lash), 1.0) * color.a, inside * max(shut, lash));
}
void main() {
    vec2 p = (qt_TexCoord0 * size - origin) / unit;
    vec3 all = pull(j0, p) + pull(j1, p) + pull(j2, p) + pull(j3, p) + pull(j4, p) + pull(j5, p) + pull(j6, p) + pull(j7, p);
    p += all.xy * (1.0 - smoothstep(193.0, 205.0, p.y));    // what leans on the bar stays there
    vec2 at = (p * unit + origin) / size;
    vec4 color = at == clamp(at, 0.0, 1.0) ? texture(source, at) : vec4(0.0);
    color = lid(j0, p, color); color = lid(j1, p, color); color = lid(j2, p, color); color = lid(j3, p, color);
    color = lid(j4, p, color); color = lid(j5, p, color); color = lid(j6, p, color); color = lid(j7, p, color);
    color.rgb = min(color.rgb * (1.0 + all.z), vec3(color.a));
    fragColor = color * qt_Opacity;
}
