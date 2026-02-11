// ContractListView.swift
// 合同列表视图

import SwiftUI

struct ContractListView: View {
    @State private var contracts: [Contract] = []
    @State private var isLoading = false
    @State private var searchText = ""
    @State private var currentPage = 1
    @State private var totalPages = 1
    @State private var showingUpload = false
    @State private var selectedContract: Contract?
    
    var body: some View {
        NavigationView {
            ZStack {
                // 背景
                Color(red: 0.96, green: 0.95, blue: 0.94) // 莫兰迪米色
                    .ignoresSafeArea()
                
                VStack {
                    // 搜索栏
                    HStack {
                        Image(systemName: "magnifyingglass")
                            .foregroundColor(.gray)
                        TextField("搜索合同...", text: $searchText)
                            .textFieldStyle(PlainTextFieldStyle())
                            . onSubmit {
                                Task { await loadContracts() }
                            }
                        if !searchText.isEmpty {
                            Button(action: { searchText = "" }) {
                                Image(systemName: "xmark.circle.fill")
                                    .foregroundColor(.gray)
                            }
                        }
                    }
                    .padding(10)
                    .background(Color.white)
                    .cornerRadius(8)
                    .padding(.horizontal)
                    
                    if isLoading && contracts.isEmpty {
                        ProgressView("加载中...")
                            .frame(maxWidth: .infinity, maxHeight: .infinity)
                    } else if contracts.isEmpty {
                        VStack(spacing: 16) {
                            Image(systemName: "doc.text")
                                .font(.system(size: 50))
                                .foregroundColor(.gray)
                            Text("暂无合同")
                                .foregroundColor(.gray)
                        }
                        .frame(maxWidth: .infinity, maxHeight: .infinity)
                    } else {
                        List {
                            ForEach(contracts) { contract in
                                ContractRowView(contract: contract)
                                    .onTapGesture {
                                        selectedContract = contract
                                    }
                                    .onAppear {
                                        if contract.id == contracts.last?.id && currentPage < totalPages {
                                            currentPage += 1
                                            Task { await loadMoreContracts() }
                                        }
                                    }
                            }
                        }
                        .listStyle(PlainListStyle())
                        .refreshable {
                            await loadContracts()
                        }
                    }
                }
            }
            .navigationTitle("合同列表")
            .toolbar {
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button(action: { showingUpload = true }) {
                        Image(systemName: "plus")
                    }
                }
            }
            .sheet(isPresented: $showingUpload) {
                UploadView { _ in
                    Task { await loadContracts() }
                }
            }
            .sheet(item: $selectedContract) { contract in
                ContractDetailView(contract: contract)
            }
            .task {
                await loadContracts()
            }
        }
    }
    
    private func loadContracts() async {
        isLoading = true
        currentPage = 1
        
        do {
            let response = try await APIClient.shared.getContracts(
                page: currentPage,
                search: searchText.isEmpty ? nil : searchText
            )
            await MainActor.run {
                contracts = response.items
                totalPages = response.totalPages
                isLoading = false
            }
        } catch {
            await MainActor.run {
                isLoading = false
            }
            print("加载失败: \(error)")
        }
    }
    
    private func loadMoreContracts() async {
        do {
            let response = try await APIClient.shared.getContracts(
                page: currentPage,
                search: searchText.isEmpty ? nil : searchText
            )
            await MainActor.run {
                contracts.append(contentsOf: response.items)
            }
        } catch {
            print("加载更多失败: \(error)")
        }
    }
}

// MARK: - 合同行视图

struct ContractRowView: View {
    let contract: Contract
    
    var body: some View {
        HStack(alignment: .top, spacing: 12) {
            // 序号
            Text("\(contract.id)")
                .font(.system(size: 14, design: .serif))
                .foregroundColor(Color(red: 0.72, green: 0.69, blue: 0.64))
                .frame(width: 30)
            
            VStack(alignment: .leading, spacing: 6) {
                // 合同名称
                Text(contract.displayName)
                    .font(.headline)
                    .lineLimit(1)
                
                // 甲方乙方
                HStack {
                    if let partyA = contract.partyA {
                        Text("甲: \(partyA)")
                            .font(.caption)
                            .foregroundColor(.secondary)
                            .lineLimit(1)
                    }
                }
                
                // 金额和状态
                HStack {
                    Text(contract.formattedAmount)
                        .font(.system(size: 15, design: .serif))
                        .fontWeight(.medium)
                    
                    Spacer()
                    
                    Text(contract.statusText)
                        .font(.caption)
                        .padding(.horizontal, 8)
                        .padding(.vertical, 2)
                        .background(statusBackgroundColor)
                        .foregroundColor(statusForegroundColor)
                        .cornerRadius(4)
                }
            }
        }
        .padding(.vertical, 8)
    }
    
    private var statusBackgroundColor: Color {
        switch contract.statusText {
        case "有效": return Color(red: 0.71, green: 0.75, blue: 0.69)
        case "即将到期": return Color(red: 0.79, green: 0.72, blue: 0.70)
        case "已到期": return Color(red: 0.77, green: 0.66, blue: 0.60)
        default: return Color.gray.opacity(0.2)
        }
    }
    
    private var statusForegroundColor: Color {
        switch contract.statusText {
        case "有效": return Color(red: 0.24, green: 0.23, blue: 0.22)
        default: return .white
        }
    }
}
