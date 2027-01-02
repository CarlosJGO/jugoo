import QtQuick
import theme 1.0

// Space mist that frames the edge of the bar; the drawing is in mist.frag.
ShaderEffect {
    property size size: Qt.size(width, height)
    property real edge: height / 2
    property color inkA: Theme.c("border_active")
    property color inkB: Theme.c("primary")
    property color inkC: Theme.c("accent")
    // Painted by software, or with a Qt that does not read the shader, there is no mist.
    visible: GraphicsInfo.api !== GraphicsInfo.Unknown && GraphicsInfo.api !== GraphicsInfo.Software && status !== ShaderEffect.Error
    // Resolved here: as the root, its own context is that of whoever uses it.
    fragmentShader: Qt.resolvedUrl("mist.frag.qsb")
}
