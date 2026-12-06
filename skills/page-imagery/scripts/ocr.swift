// 用 macOS Vision 识别图片里的文字：ocr <图片>...
// 每张图输出一行 JSON {"file", "texts": [{"text", "x", "y", "w", "h"}]}，坐标归一化、原点在左下。
// 任一张图读不了或识别出错就写 stderr 并以 1 退出，不输出空结果冒充“没有字”。
import Foundation
import Vision

for path in CommandLine.arguments.dropFirst() {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = false
    request.automaticallyDetectsLanguage = true  // 否则只按英文识别，中日韩文字会被读成乱码或漏掉
    do {
        try VNImageRequestHandler(url: URL(fileURLWithPath: path)).perform([request])
    } catch {
        FileHandle.standardError.write("识别失败：\(path)：\(error)\n".data(using: .utf8)!)
        exit(1)
    }
    let texts: [[String: Any]] = (request.results ?? []).compactMap { observation in
        guard let candidate = observation.topCandidates(1).first else { return nil }
        let box = observation.boundingBox
        return ["text": candidate.string, "x": box.minX, "y": box.minY, "w": box.width, "h": box.height]
    }
    let data = try! JSONSerialization.data(withJSONObject: ["file": path, "texts": texts])
    print(String(data: data, encoding: .utf8)!)
}
