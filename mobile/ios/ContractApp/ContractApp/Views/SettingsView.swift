// SettingsView.swift
// 设置视图

import SwiftUI

struct SettingsView: View {
    @EnvironmentObject var appState: AppState
    @AppStorage("baseURL") private var baseURL = "http://localhost:8080"
    @State private var showingLogoutAlert = false
    
    var body: some View {
        NavigationView {
            Form {
                Section(header: Text("服务器配置")) {
                    HStack {
                        Text("服务器地址")
                        Spacer()
                        TextField("localhost:8080", text: $baseURL)
                            .multilineTextAlignment(.trailing)
                            .autocapitalization(.none)
                            .disableAutocorrection(true)
                            .onChange(of: baseURL) { newValue in
                                APIClient.shared.setBaseURL(newValue)
                            }
                    }
                }
                
                Section(header: Text("账户")) {
                    HStack {
                        Text("当前用户")
                        Spacer()
                        Text("admin")
                            .foregroundColor(.secondary)
                    }
                    
                    Button(action: { showingLogoutAlert = true }) {
                        HStack {
                            Spacer()
                            Text("退出登录")
                                .foregroundColor(.red)
                            Spacer()
                        }
                    }
                }
                
                Section(header: Text("关于")) {
                    HStack {
                        Text("版本")
                        Spacer()
                        Text("1.0.0")
                            .foregroundColor(.secondary)
                    }
                    
                    Link(destination: URL(string: "https://github.com")!) {
                        HStack {
                            Text("GitHub")
                            Spacer()
                            Image(systemName: "arrow.up.right.square")
                                .foregroundColor(.secondary)
                        }
                    }
                }
            }
            .navigationTitle("设置")
            .alert("确认退出", isPresented: $showingLogoutAlert) {
                Button("取消", role: .cancel) {}
                Button("退出", role: .destructive) {
                    APIClient.shared.setAuthToken(nil)
                    appState.logout()
                }
            } message: {
                Text("确定要退出登录吗？")
            }
        }
    }
}
