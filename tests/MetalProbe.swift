// macOS | 在終端機使用 xcrun swift MetalProbe.swift 執行。
// 本測試不讀寫個人資料、不連網。它會繪製一個 64×64 的離屏三角形並檢查像素。
import Foundation
import CoreGraphics
import Metal

func fail(_ message: String, _ code: Int32) -> Never {
    print("FAIL [\(code)] \(message)")
    exit(code)
}

let devices = MTLCopyAllDevices()
let selected = MTLCreateSystemDefaultDevice()
print("Metal devices (\(devices.count))", devices.map { $0.name })
print("Default GPU", selected?.name ?? "nil")
guard let gpu = selected ?? devices.first else {
    fail("這個程序沒有取得 Metal 裝置。請比對一般終端機與 Codex 的結果。", 1)
}
guard let queue = gpu.makeCommandQueue() else {
    fail("無法建立 GPU 指令佇列。", 2)
}

let shader = """
#include <metal_stdlib>
using namespace metal;
vertex float4 triangle(uint i [[vertex_id]]) {
    const float2 p[3] = {float2(-0.8,-0.8), float2(0.8,-0.8), float2(0,0.8)};
    return float4(p[i], 0.5, 1.0);
}
fragment float4 green() { return float4(0,1,0,1); }
"""
let pipeline: MTLRenderPipelineState
do {
    let lib = try gpu.makeLibrary(source: shader, options: nil)
    let config = MTLRenderPipelineDescriptor()
    config.vertexFunction = lib.makeFunction(name: "triangle")
    config.fragmentFunction = lib.makeFunction(name: "green")
    config.colorAttachments[0].pixelFormat = .rgba8Unorm
    pipeline = try gpu.makeRenderPipelineState(descriptor: config)
} catch {
    fail("Metal shader 或渲染管線建立失敗。\(error)", 3)
}
let size = 64
let td = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm,
                                                  width: size, height: size, mipmapped: false)
td.usage = [.renderTarget]
td.storageMode = .shared
guard let target = gpu.makeTexture(descriptor: td), let command = queue.makeCommandBuffer() else {
    fail("無法建立離屏材質或指令緩衝區。", 4)
}
let pass = MTLRenderPassDescriptor()
pass.colorAttachments[0].texture = target
pass.colorAttachments[0].loadAction = .clear
pass.colorAttachments[0].storeAction = .store
pass.colorAttachments[0].clearColor = MTLClearColorMake(0, 0, 0, 1)
guard let encoder = command.makeRenderCommandEncoder(descriptor: pass) else {
    fail("無法建立渲染編碼器。", 5)
}
encoder.setRenderPipelineState(pipeline)
encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
encoder.endEncoding()
command.commit()
command.waitUntilCompleted()
guard command.status == .completed else {
    fail("GPU 指令未完成。\(String(describing: command.error))", 6)
}
var pixels = [UInt8](repeating: 0, count: size * size * 4)
pixels.withUnsafeMutableBytes { bytes in
    target.getBytes(bytes.baseAddress!, bytesPerRow: size * 4,
                    from: MTLRegionMake2D(0, 0, size, size), mipmapLevel: 0)
}
let mid = 4 * (size / 2 * size + size / 2)
guard Array(pixels[mid..<(mid+4)]) == [0,255,0,255],
      Array(pixels[0..<4]) == [0,0,0,255] else {
    fail("三角形中央或背景像素不符預期。", 7)
}
print("PASS Metal render | \(gpu.name) | 64×64 triangle verified")
