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
                Picker("When she comes", selection: $settings.presence) {
                    ForEach(Presence.allCases, id: \.self) { Text($0.title) }
                }
                .pickerStyle(.segmented)
            } footer: {
                Text(note).foregroundStyle(.secondary)
            }
            Section {
                length("Work", $settings.work, in: 5...120, step: 5)
                length("Break", $settings.rest, in: 1...30, step: 1)
            } footer: {
                Text(
                    "If the screen is off for as long as a break, that counts as one, and your work time starts over."
                )
                .foregroundStyle(.secondary)
            }
            .disabled(settings.presence != .timer)
        }
        .pane()
    }

    private var note: String {
        switch settings.presence {
        case .timer: "She is away while you work, comes for your break, and goes home after it."
        case .always: "She strolls in the distance while you work, and comes close when your hands rest."
        case .never: "She stays at home, and no time is counted."
        }
    }

    private func length(
        _ title: String, _ minutes: Binding<Double>, in range: ClosedRange<Double>, step: Double
    ) -> some View {
        LabeledContent(title) {
            HStack {
                Text("\(minutes.wrappedValue.formatted()) min").monospacedDigit()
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
                    Text("Mint").font(.headline)
                }
                .frame(maxWidth: .infinity)
                .frame(height: Self.tall * Self.sizes.upperBound + 24, alignment: .bottom)
            }
            Section {
                Slider(value: $settings.size, in: Self.sizes) {
                    Text("Size")
                } minimumValueLabel: {
                    Text("Small")
                } maximumValueLabel: {
                    Text("Large")
                }
            }
        }
        .pane()
    }
}

/// How the app starts, and which one it is.
struct GeneralPane: View {
    let settings: Settings
    @State private var status = SMAppService.mainApp.status
    @State private var fault: String?

    var body: some View {
        Form {
            Section {
                Toggle("Open at login", isOn: opensAtLogin)
                if status == .requiresApproval {
                    LabeledContent("This needs your permission in System Settings") {
                        Button("Open") { SMAppService.openSystemSettingsLoginItems() }
                    }
                }
                if let fault { Text(fault).foregroundStyle(.red) }
            }
            Section {
                LabeledContent("Version", value: version)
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
        settings.awaitsLogin = false  // from now on the user decides
        do {
            if isWanted { try SMAppService.mainApp.register() } else { try SMAppService.mainApp.unregister() }
            fault = nil
        } catch {
            fault = "This could not be changed: \(error.localizedDescription)"
        }
        status = SMAppService.mainApp.status
    }
}
