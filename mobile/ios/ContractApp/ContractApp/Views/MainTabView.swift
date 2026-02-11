// MainTabView.swift
// 主标签视图

import SwiftUI

struct MainTabView: View {
    @EnvironmentObject var appState: AppState
    
    var body: some View {
        TabView {
            ContractListView()
                .tabItem {
                    Image(systemName: "doc.text.fill")
                    Text("合同")
                }
            
            StatsView()
                .tabItem {
                    Image(systemName: "chart.pie.fill")
                    Text("统计")
                }
            
            SettingsView()
                .tabItem {
                    Image(systemName: "gear")
                    Text("设置")
                }
        }
        .accentColor(Color(red: 0.79, green: 0.72, blue: 0.70)) // 莫兰迪粉色
    }
}
