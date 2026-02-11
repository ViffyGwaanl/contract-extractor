// Models.swift
// 数据模型

import Foundation

// MARK: - Token

struct Token: Decodable {
    let accessToken: String
    let tokenType: String
    let expiresIn: Int
    
    enum CodingKeys: String, CodingKey {
        case accessToken = "access_token"
        case tokenType = "token_type"
        case expiresIn = "expires_in"
    }
}

// MARK: - 合同

struct Contract: Identifiable, Decodable {
    let id: Int
    let fileName: String
    let contractName: String?
    let contractType: String?
    let partyA: String?
    let partyB: String?
    let totalAmount: String?
    let signDate: String?
    let endDate: String?
    let status: String
    let confidenceScore: Double?
    let createdAt: String
    let completedAt: String?
    
    enum CodingKeys: String, CodingKey {
        case id, fileName, contractName, contractType
        case partyA, partyB, totalAmount, signDate, endDate
        case status, confidenceScore, createdAt, completedAt
    }
    
    // 计算属性
    var displayName: String {
        contractName ?? fileName
    }
    
    var statusText: String {
        guard let endDate = endDate else { return "未知" }
        let formatter = DateFormatter()
        formatter.dateFormat = "yyyy-MM-dd"
        guard let end = formatter.date(from: endDate) else { return "未知" }
        let today = Date()
        let diff = Calendar.current.dateComponents([.day], from: today, to: end).day ?? 0
        
        if diff < 0 { return "已到期" }
        if diff <= 30 { return "即将到期" }
        return "有效"
    }
    
    var statusColor: String {
        switch statusText {
        case "有效": return "green"
        case "即将到期": return "orange"
        case "已到期": return "red"
        default: return "gray"
        }
    }
    
    var formattedAmount: String {
        guard let amount = totalAmount else { return "-" }
        return "¥\(amount)"
    }
    
    var confidencePercent: String {
        guard let score = confidenceScore else { return "-" }
        return "\(Int(score * 100))%"
    }
}

// MARK: - 合同列表响应

struct ContractListResponse: Decodable {
    let items: [Contract]
    let total: Int
    let page: Int
    let pageSize: Int
    let totalPages: Int
    
    enum CodingKeys: String, CodingKey {
        case items, total, page
        case pageSize = "page_size"
        case totalPages = "total_pages"
    }
}

// MARK: - 上传响应

struct UploadResponse: Decodable {
    let success: Bool
    let contractId: Int?
    let message: String
    let filename: String
    
    enum CodingKeys: String, CodingKey {
        case success, message, filename
        case contractId = "contract_id"
    }
}

// MARK: - 统计

struct StatsSummary: Decodable {
    let totalContracts: Int
    let completedContracts: Int
    let failedContracts: Int
    let processingContracts: Int
    let totalAmount: String
    let avgConfidence: String
    let expiringSoon: Int
    let statusDistribution: [String: Int]
    let typeDistribution: [String: Int]
    
    enum CodingKeys: String, CodingKey {
        case totalContracts, completedContracts, failedContracts
        case processingContracts, totalAmount, avgConfidence
        case expiringSoon, statusDistribution, typeDistribution
    }
}

// MARK: - 错误响应

struct ErrorResponse: Decodable {
    let success: Bool?
    let error: ErrorDetail?
    
    struct ErrorDetail: Decodable {
        let code: Int?
        let message: String?
    }
}
