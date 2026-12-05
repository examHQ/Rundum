import CoreGraphics
import CoreText
import Foundation

// Grows every glyph of a font by <delta> units with ROUND joins: every outer corner gains a radius of <delta>.
// Used by make.py to build Rundum from Rubik.
// Output: the new outlines as JSON, by glyph index.
// usage: embolden <font file> <delta> <out.json>

let args = CommandLine.arguments
let cgFont = CGFont(CGDataProvider(url: URL(fileURLWithPath: args[1]) as CFURL)!)!
let delta = CGFloat(Double(args[2])!)
let font = CTFontCreateWithGraphicsFont(cgFont, CGFloat(cgFont.unitsPerEm), nil, nil)

var out: [String: Any] = [:]
for gid in 0..<CTFontGetGlyphCount(font) {
    guard let raw = CTFontCreatePathForGlyph(font, CGGlyph(gid), nil), !raw.isEmpty else { continue }
    let shape = raw.normalized(using: .winding)
    // The shape and a band of twice the width along its outline, drawn with mitred corners.
    let rim = shape.copy(strokingWithWidth: 2 * abs(delta), lineCap: .round, lineJoin: .round, miterLimit: 12)
    let fat = delta >= 0 ? shape.union(rim, using: .winding) : shape.subtracting(rim, using: .winding)

    var contours: [[[Any]]] = []
    var current: [[Any]] = []
    var last = CGPoint.zero
    func n(_ v: CGFloat) -> Double { (Double(v) * 100).rounded() / 100 }
    fat.applyWithBlock { e in
        let p = e.pointee.points
        switch e.pointee.type {
        case .moveToPoint:
            if !current.isEmpty { contours.append(current) }
            current = [["M", n(p[0].x), n(p[0].y)]]; last = p[0]
        case .addLineToPoint:
            current.append(["L", n(p[0].x), n(p[0].y)]); last = p[0]
        case .addQuadCurveToPoint:
            let c1 = CGPoint(x: last.x + 2 / 3 * (p[0].x - last.x), y: last.y + 2 / 3 * (p[0].y - last.y))
            let c2 = CGPoint(x: p[1].x + 2 / 3 * (p[0].x - p[1].x), y: p[1].y + 2 / 3 * (p[0].y - p[1].y))
            current.append(["C", n(c1.x), n(c1.y), n(c2.x), n(c2.y), n(p[1].x), n(p[1].y)]); last = p[1]
        case .addCurveToPoint:
            current.append(["C", n(p[0].x), n(p[0].y), n(p[1].x), n(p[1].y), n(p[2].x), n(p[2].y)]); last = p[2]
        case .closeSubpath: break
        @unknown default: break
        }
    }
    if !current.isEmpty { contours.append(current) }
    out[String(gid)] = contours
}
try! JSONSerialization.data(withJSONObject: out).write(to: URL(fileURLWithPath: args[3]))
print("changed the weight of \(out.count) glyphs by \(delta)")
