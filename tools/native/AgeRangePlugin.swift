
// ---- 나이대 확인 (CI 가 AppDelegate.swift 뒤에 붙입니다) ----
// 법으로 나이 확인이 필요한 지역의 계정에서만 묻는다. 받은 나이대는 화면(JS)에만 넘기고 서버로 보내지 않는다.
@objc(AgeRangePlugin)
public class AgeRangePlugin: CAPPlugin, CAPBridgedPlugin {
    public let identifier = "AgeRangePlugin"
    public let jsName = "AgeRange"
    public let pluginMethods: [CAPPluginMethod] = [CAPPluginMethod(name: "check", returnType: CAPPluginReturnPromise)]

    @objc func check(_ call: CAPPluginCall) {
        guard #available(iOS 26.2, *) else { call.resolve(["need": false]); return }
        Task { @MainActor in
            var need = false
            do {
                need = try await AgeRangeService.shared.isEligibleForAgeFeatures
                guard need else { call.resolve(["need": false]); return }
                guard let vc = self.bridge?.viewController else { call.resolve(["need": true, "err": true]); return }
                let res = try await AgeRangeService.shared.requestAgeRange(ageGates: 13, 16, 18, in: vc)
                switch res {
                case .sharing(let range):
                    var out: [String: Any] = ["need": true, "known": true]
                    if let v = range.lowerBound { out["lower"] = v }
                    if let v = range.upperBound { out["upper"] = v }
                    call.resolve(out)
                case .declinedSharing:
                    call.resolve(["need": true, "known": false])
                @unknown default:
                    call.resolve(["need": true, "known": false])
                }
            } catch {
                call.resolve(["need": need, "err": true])
            }
        }
    }
}
