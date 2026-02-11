// ContractAppApp.swift
// 合同管理系统 - iOS客户端

import SwiftUI

@main
struct ContractAppApp: App {
    @StateObject private var appState = AppState()
    
    var body: some Scene {
        WindowGroup {
            if appState.isLoggedIn {
                MainTabView()
                    .environmentObject(appState)
            } else {
                LoginView()
                    .environmentObject(appState)
            }
        }
    }
}

// MARK: - App State
class AppState: ObservableObject {
    @Published var isLoggedIn = false
    @Published var authToken: String?
    @Published var baseURL = "http://localhost:8080"
    
    init() {
        // 从UserDefaults恢复登录状态
        self.authToken = UserDefaults.standard.string(forKey: "authToken")
        self.isLoggedIn = authToken != nil
    }
    
    func login(token: String) {
        self.authToken = token
        self.isLoggedIn = true
        UserDefaults.standard.set(token, forKey: "authToken")
    }
    
    func logout() {
        self.authToken = nil
        self.isLoggedIn = false
        UserDefaults.standard.removeObject(forKey: "authToken")
    }
}
