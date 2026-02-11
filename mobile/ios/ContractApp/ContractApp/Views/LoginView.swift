// LoginView.swift
// 登录页面

import SwiftUI

struct LoginView: View {
    @EnvironmentObject var appState: AppState
    @State private var username = ""
    @State private var password = ""
    @State private var isLoading = false
    @State private var errorMessage = ""
    @State private var showingSettings = false
    
    var body: some View {
        NavigationView {
            VStack(spacing: 24) {
                // Logo
                Image(systemName: "doc.text.fill")
                    .font(.system(size: 60))
                    .foregroundColor(Color(red: 0.79, green: 0.72, blue: 0.70)) // 莫兰迪粉色
                
                Text("合同管理系统")
                    .font(.title)
                    .fontWeight(.medium)
                
                Text("Contract Management")
                    .font(.subheadline)
                    .foregroundColor(.secondary)
                
                VStack(spacing: 16) {
                    TextField("用户名", text: $username)
                        .textFieldStyle(RoundedBorderTextFieldStyle())
                        .autocapitalization(.none)
                        .disableAutocorrection(true)
                    
                    SecureField("密码", text: $password)
                        .textFieldStyle(RoundedBorderTextFieldStyle())
                    
                    if !errorMessage.isEmpty {
                        Text(errorMessage)
                            .foregroundColor(.red)
                            .font(.caption)
                    }
                    
                    Button(action: login) {
                        HStack {
                            if isLoading {
                                ProgressView()
                                    .progressViewStyle(CircularProgressViewStyle(tint: .white))
                            }
                            Text("登录")
                                .fontWeight(.medium)
                        }
                        .frame(maxWidth: .infinity)
                        .padding()
                        .background(Color(red: 0.24, green: 0.23, blue: 0.22)) // 莫兰迪深色
                        .foregroundColor(.white)
                        .cornerRadius(8)
                    }
                    .disabled(isLoading || username.isEmpty || password.isEmpty)
                }
                .padding(.horizontal, 40)
                .padding(.top, 20)
                
                Spacer()
            }
            .padding()
            .navigationBarItems(trailing: 
                Button(action: { showingSettings = true }) {
                    Image(systemName: "gear")
                }
            )
            .sheet(isPresented: $showingSettings) {
                SettingsView()
            }
        }
    }
    
    private func login() {
        isLoading = true
        errorMessage = ""
        
        Task {
            do {
                let token = try await APIClient.shared.login(username: username, password: password)
                APIClient.shared.setAuthToken(token.accessToken)
                await MainActor.run {
                    appState.login(token: token.accessToken)
                }
            } catch {
                await MainActor.run {
                    errorMessage = error.localizedDescription
                    isLoading = false
                }
            }
        }
    }
}
