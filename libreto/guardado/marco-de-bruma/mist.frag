#version 440
// A frame of nebula along the lower edge of the bar (Mist.qml): a straight, dense band that
// fades out softly above and below. It does not move. Compiled with:
//   /usr/lib/qt6/bin/qsb --qt6 --qsbversion 64 -o mist.frag.qsb mist.frag
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float edge;     // where the bar ends, in px
    vec2 size;      // of the item, in px
    vec4 inkA; vec4 inkB; vec4 inkC;
};

float hash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * 0.1031);
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float clouds(vec2 p) {
    return 0.5 * noise(p) + 0.3 * noise(p * 2.1 + 17.0) + 0.2 * noise(p * 4.3 + 41.0);
}
void main() {
    vec2 p = qt_TexCoord0 * size;
    float body = clouds(vec2(p.x / 38.0, p.y / 9.0));
    float off = p.y - edge, room = off < 0.0 ? edge : size.y - edge;
    // The cloud only frays the fade a little: the band stays straight.
    float far = abs(off) / (room * mix(0.75, 1.0, smoothstep(0.3, 0.7, body)));
    float alpha = 0.95 * (1.0 - smoothstep(0.2, 1.0, far)) * qt_Opacity;

    vec3 color = mix(inkA.rgb, inkB.rgb, smoothstep(0.3, 0.65, clouds(vec2(p.x / 110.0, 3.0))));
    color = mix(color, inkC.rgb, 0.6 * smoothstep(0.45, 0.7, clouds(vec2(p.x / 150.0, 9.0))));
    color *= 0.65 + 0.6 * body;
    fragColor = vec4(min(color, vec3(1.0)) * alpha, alpha);
}
