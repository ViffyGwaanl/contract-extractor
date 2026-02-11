// StatsView.swift
// 统计视图

import SwiftUI
import Charts

struct StatsView: View {
    @State private var stats: StatsSummary?
    @State private var isLoading = true
    
    var body: some View {
        NavigationView {
            ZStack {
                Color(red: 0.96, green: 0.95, blue: 0.94)
                    .ignoresSafeArea()
                
                if isLoading {
                    ProgressView("加载中...")
                } else if let stats = stats {
                    ScrollView {
                        VStack(spacing: 20) {
                            // 统计卡片
                            LazyVGrid(columns: [GridItem(.flexible()), GridItem(.flexible())], spacing: 16) {
                                StatCard(title: "合同总数", value: "\(stats.totalContracts)", icon: "doc.text.fill")
                                StatCard(title: "总金额", value: stats.totalAmount, icon: "yensign.circle.fill")
                                StatCard(title: "平均置信度", value: stats.avgConfidence, icon: "checkmark.circle.fill")
                                StatCard(title: "即将到期", value: "\(stats.expiringSoon)", icon: "exclamationmark.triangle.fill", highlight: stats.expiringSoon > 0)
                            }
                            .padding(.horizontal)
                            
                            // 状态分布
                            if !stats.statusDistribution.isEmpty {
                                VStack(alignment: .leading, spacing: 12) {
                                    Text("状态分布")
                                        .font(.headline)
                                        .padding(.horizontal)
                                    
                                    Chart(Array(stats.statusDistribution.sorted(by: { $0.key < $1.key }).enumerated()), id: \.element.key) { index, item in
                                        BarMark(
                                            x: .value("状态", item.key),
                                            y: .value("数量", item.value)
                                        )
                                        .foregroundStyle(Color(hue: Double(index) * 0.1, saturation: 0.3, brightness: 0.7))
                                    }
                                    .frame(height: 200)
                                    .padding(.horizontal)
                                }
                                .background(Color.white)
                                .cornerRadius(12)
                                .padding(.horizontal)
                            }
                            
                            // 类型分布
                            if !stats.typeDistribution.isEmpty {
                                VStack(alignment: .leading, spacing: 12) {
                                    Text("类型分布")
                                        .font(.headline)
                                        .padding(.horizontal)
                                    
                                    Chart(Array(stats.typeDistribution.enumerated()), id: \.element.key) { index, item in
                                        SectorMark(
                                            angle: .value("数量", item.value),
                                            innerRadius: .ratio(0.5),
                                            angularInset: 1.5
                                        )
                                        .cornerRadius(4)
                                        .foregroundStyle(Color(hue: Double(index) * 0.15, saturation: 0.3, brightness: 0.7))
                                    }
                                    .frame(height: 200)
                                    .padding(.horizontal)
                                }
                                .background(Color.white)
                                .cornerRadius(12)
                                .padding(.horizontal)
                            }
                            
                            Spacer(minLength: 20)
                        }
                    }
                }
            }
            .navigationTitle("数据统计")
            .task {
                await loadStats()
            }
        }
    }
    
    private func loadStats() async {
        do {
            let data = try await APIClient.shared.getStats()
            await MainActor.run {
                stats = data
                isLoading = false
            }
        } catch {
            await MainActor.run {
                isLoading = false
            }
            print("加载统计失败: \(error)")
        }
    }
}

// MARK: - 统计卡片

struct StatCard: View {
    let title: String
    let value: String
    let icon: String
    var highlight: Bool = false
    
    var body: some View {
        VStack(spacing: 8) {
            Image(systemName: icon)
                .font(.title2)
                .foregroundColor(highlight ? Color(red: 0.79, green: 0.72, blue: 0.70) : Color(red: 0.36, green: 0.35, blue: 0.32))
            
            Text(value)
                .font(.system(size: 24, design: .serif))
                .fontWeight(.medium)
            
            Text(title)
                .font(.caption)
                .foregroundColor(.secondary)
        }
        .frame(maxWidth: .infinity)
        .padding()
        .background(Color.white)
        .cornerRadius(12)
    }
}
