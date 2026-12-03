// Reads image paths (1280x720 frames) from stdin, prints TSV: file, region, text
// Regions: L/R = event labels under health bars, T = timer, N = name strip (every 20th frame), HL/HR = health fill fraction
import Foundation
import Vision
import CoreGraphics
import ImageIO

func load(_ p: String) -> CGImage? {
    guard let src = CGImageSourceCreateWithURL(URL(fileURLWithPath: p) as CFURL, nil) else { return nil }
    return CGImageSourceCreateImageAtIndex(src, 0, nil)
}

func ocr(_ img: CGImage, _ r: CGRect) -> String {
    guard let c = img.cropping(to: r) else { return "" }
    let req = VNRecognizeTextRequest()
    req.recognitionLevel = .accurate
    req.usesLanguageCorrection = false
    req.recognitionLanguages = ["en-US", "ja-JP"]
    try? VNImageRequestHandler(cgImage: c).perform([req])
    return (req.results ?? []).compactMap { $0.topCandidates(1).first?.string }.joined(separator: " | ")
}

// fraction of "filled" (bright yellow/orange) pixels along one row of the health bar
func health(_ img: CGImage, x0: Int, x1: Int, y: Int) -> Double {
    guard let c = img.cropping(to: CGRect(x: x0, y: y, width: x1 - x0, height: 1)),
          let ctx = CGContext(data: nil, width: x1 - x0, height: 1, bitsPerComponent: 8, bytesPerRow: (x1 - x0) * 4,
                              space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
    else { return -1 }
    ctx.draw(c, in: CGRect(x: 0, y: 0, width: x1 - x0, height: 1))
    let p = ctx.data!.bindMemory(to: UInt8.self, capacity: (x1 - x0) * 4)
    var n = 0
    for i in 0..<(x1 - x0) { let r = p[i*4], g = p[i*4+1]; if r > 180 && g > 110 { n += 1 } }
    return Double(n) / Double(x1 - x0)
}

var idx = 0
while let line = readLine() {
    let f = line.trimmingCharacters(in: .whitespaces)
    guard let img = load(f) else { continue }
    var out: [(String, String)] = []
    out.append(("L", ocr(img, CGRect(x: 0, y: 170, width: 330, height: 260))))
    out.append(("R", ocr(img, CGRect(x: 950, y: 170, width: 330, height: 260))))
    out.append(("T", ocr(img, CGRect(x: 585, y: 15, width: 110, height: 85))))
    if idx % 20 == 0 {
        out.append(("NL", ocr(img, CGRect(x: 0, y: 0, width: 600, height: 110))))
        out.append(("NR", ocr(img, CGRect(x: 680, y: 0, width: 600, height: 110))))
    }
    out.append(("HL", String(format: "%.3f", [58, 62, 66, 74, 78, 82].map { health(img, x0: 140, x1: 570, y: $0) }.max()!)))
    out.append(("HR", String(format: "%.3f", [58, 62, 66, 74, 78, 82].map { health(img, x0: 710, x1: 1140, y: $0) }.max()!)))
    for (k, v) in out where !v.isEmpty { print("\(f)\t\(k)\t\(v)") }
    fflush(stdout)
    idx += 1
}
