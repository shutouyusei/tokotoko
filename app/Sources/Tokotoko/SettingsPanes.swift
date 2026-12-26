import ServiceManagement
import SwiftUI

extension View {
    /// The look that all panes share.
    fileprivate func pane() -> some View {
        formStyle(.grouped).frame(width: 440).fixedSize(horizontal: false, vertical: true)
    }
}

/// When she comes, and for how long people work and rest.
struct TimerPane: View {
    @Bindable var settings: Settings

    var body: some View {
        Form {
            Section {
                Picker("出方", selection: $settings.presence) {
                    ForEach(Presence.allCases, id: \.self) { Text($0.title) }
                }
                .pickerStyle(.segmented)
            } footer: {
                Text(note).foregroundStyle(.secondary)
            }
            Section {
                length("作業", $settings.work, in: 5...120, step: 5)
                length("休憩", $settings.rest, in: 1...30, step: 1)
            } footer: {
                Text("休憩と同じ長さ以上、画面が消えていたら、休憩したとみなして数え直します。")
                    .foregroundStyle(.secondary)
            }
            .disabled(settings.presence != .timer)
        }
        .pane()
    }

    private var note: String {
        switch settings.presence {
        case .timer: "作業中はいません。休憩の時間に来て、終わると帰ります。"
        case .always: "作業中は遠くを歩いています。手が止まると、のぞきに来ます。"
        case .never: "来ません。時間も数えません。"
        }
    }

    private func length(
        _ title: String, _ minutes: Binding<Double>, in range: ClosedRange<Double>, step: Double
    ) -> some View {
        LabeledContent(title) {
            HStack {
                Text("\(minutes.wrappedValue.formatted())分").monospacedDigit()
                Stepper(title, value: minutes, in: range, step: step).labelsHidden()
            }
        }
    }
}

/// Who comes, and how large she is.
struct CharacterPane: View {
    /// Height of the picture when she has the usual size.
    private static let tall = 150.0
    private static let sizes = 0.6...1.4

    @Bindable var settings: Settings
    let portrait: CGImage?

    var body: some View {
        Form {
            Section {
                VStack {
                    if let portrait {
                        Image(decorative: portrait, scale: 1)
                            .resizable()
                            .scaledToFit()
                            .frame(height: Self.tall * settings.size)
                    }
                    Text("ミント").font(.headline)
                }
                .frame(maxWidth: .infinity)
                .frame(height: Self.tall * Self.sizes.upperBound + 24, alignment: .bottom)
            }
            Section {
                Slider(value: $settings.size, in: Self.sizes) {
                    Text("大きさ")
                } minimumValueLabel: {
                    Text("小")
                } maximumValueLabel: {
                    Text("大")
                }
            }
        }
        .pane()
    }
}

/// How the app starts, and which one it is.
struct GeneralPane: View {
    @State private var status = SMAppService.mainApp.status
    @State private var fault: String?

    var body: some View {
        Form {
            Section {
                Toggle("ログイン時に自動で開く", isOn: opensAtLogin)
                if status == .requiresApproval {
                    LabeledContent("システム設定での許可が必要です") {
                        Button("開く") { SMAppService.openSystemSettingsLoginItems() }
                    }
                }
                if let fault { Text(fault).foregroundStyle(.red) }
            }
            Section {
                LabeledContent("バージョン", value: version)
            }
        }
        .pane()
        .onAppear { status = SMAppService.mainApp.status }
        .onReceive(NotificationCenter.default.publisher(for: NSApplication.didBecomeActiveNotification)) {
            _ in
            status = SMAppService.mainApp.status  // it may have been changed in the system settings
        }
    }

    private var version: String {
        Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "–"
    }

    private var opensAtLogin: Binding<Bool> {
        Binding(get: { status == .enabled }, set: { open(atLogin: $0) })
    }

    private func open(atLogin isWanted: Bool) {
        do {
            if isWanted { try SMAppService.mainApp.register() } else { try SMAppService.mainApp.unregister() }
            fault = nil
        } catch {
            fault = "変えられませんでした: \(error.localizedDescription)"
        }
        status = SMAppService.mainApp.status
    }
}
