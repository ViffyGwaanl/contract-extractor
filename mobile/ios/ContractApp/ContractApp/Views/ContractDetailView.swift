// ContractDetailView.swift
// 合同详情视图

import SwiftUI

struct ContractDetailView: View {
    let contract: Contract
    
    @State private var fullContract: Contract?
    @State private var isLoading = true
    @Environment(\.dismiss) var dismiss
    
    var body: some View {
        NavigationView {
            ZStack {
                Color(red: 0.96, green: 0.95, blue: 0.94)
                    .ignoresSafeArea()
                
                if isLoading {
                    ProgressView("加载中...")
                } else if let contract = fullContract {
                    ScrollView {
                        VStack(spacing: 20) {
                            // 基本信息
                            DetailSection(title: "基本信息") {
                                DetailRow(label: "合同编号", value: contract.contractNo)
                                DetailRow(label: "合同名称", value: contract.contractName)
                                DetailRow(label: "合同类型", value: contract.contractType)
                                DetailRow(label: "签订日期", value: contract.signDate)
                                DetailRow(label: "到期日期", value: contract.endDate)
                            }
                            
                            // 合同方
                            DetailSection(title: "合同方") {
                                DetailRow(label: "甲方", value: contract.partyA)
                                DetailRow(label: "乙方", value: contract.partyB)
                            }
                            
                            // 财务信息
                            DetailSection(title: "财务信息") {
                                DetailRow(label: "合同金额", value: contract.formattedAmount)
                                DetailRow(label: "置信度", value: contract.confidencePercent)
                            }
                            
                            // 状态
                            HStack {
                                Text("状态")
                                    .font(.headline)
                                Spacer()
                                Text(contract.statusText)
                                    .padding(.horizontal, 12)
                                    .padding(.vertical, 6)
                                    .background(Color(red: 0.79, green: 0.72, blue: 0.70))
                                    .cornerRadius(6)
                            }
                            .padding()
                            .background(Color.white)
                            .cornerRadius(12)
                        }
                        .padding()
                    }
                }
            }
            .navigationTitle("合同详情")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button("关闭") {
                        dismiss()
                    }
                }
            }
            .task {
                await loadDetail()
            }
        }
    }
    
    private func loadDetail() async {
        do {
            let data = try await APIClient.shared.getContract(id: contract.id)
            await MainActor.run {
                fullContract = data
                isLoading = false
            }
        } catch {
            await MainActor.run {
                fullContract = contract
                isLoading = false
            }
        }
    }
}

// MARK: - 详情区块

struct DetailSection<Content: View>: View {
    let title: String
    @ViewBuilder let content: () -> Content
    
    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            Text(title)
                .font(.caption)
                .foregroundColor(.secondary)
                .padding(.horizontal)
            
            VStack(spacing: 0) {
                content()
            }
            .background(Color.white)
            .cornerRadius(12)
        }
    }
}

// MARK: - 详情行

struct DetailRow: View {
    let label: String
    let value: String?
    
    var body: some View {
        HStack {
            Text(label)
                .foregroundColor(.secondary)
            Spacer()
            Text(value ?? "-")
                .fontWeight(.medium)
        }
        .padding()
        .dividerOnLast()
    }
}

// MARK: - 分隔线修饰符

extension View {
    func dividerOnLast() -> some View {
        self
    }
}

// MARK: - Contract扩展

extension Contract {
    var contractNo: String? { nil }
}
