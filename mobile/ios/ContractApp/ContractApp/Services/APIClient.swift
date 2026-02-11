// APIClient.swift
// 网络请求客户端

import Foundation

class APIClient {
    static let shared = APIClient()
    
    private var baseURL: String
    private var authToken: String?
    
    private init() {
        self.baseURL = UserDefaults.standard.string(forKey: "baseURL") ?? "http://localhost:8080"
        self.authToken = UserDefaults.standard.string(forKey: "authToken")
    }
    
    func setBaseURL(_ url: String) {
        self.baseURL = url
        UserDefaults.standard.set(url, forKey: "baseURL")
    }
    
    func setAuthToken(_ token: String?) {
        self.authToken = token
        if let token = token {
            UserDefaults.standard.set(token, forKey: "authToken")
        } else {
            UserDefaults.standard.removeObject(forKey: "authToken")
        }
    }
    
    // MARK: - 通用请求方法
    
    private func request<T: Decodable>(_ endpoint: String, method: String = "GET", body: Data? = nil) async throws -> T {
        guard let url = URL(string: "\(baseURL)\(endpoint)") else {
            throw APIError.invalidURL
        }
        
        var request = URLRequest(url: url)
        request.httpMethod = method
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        
        if let token = authToken {
            request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        }
        
        if let body = body {
            request.httpBody = body
        }
        
        let (data, response) = try await URLSession.shared.data(for: request)
        
        guard let httpResponse = response as? HTTPURLResponse else {
            throw APIError.invalidResponse
        }
        
        guard (200...299).contains(httpResponse.statusCode) else {
            if let errorResponse = try? JSONDecoder().decode(ErrorResponse.self, from: data) {
                throw APIError.serverError(errorResponse.error?.message ?? "未知错误")
            }
            throw APIError.httpError(httpResponse.statusCode)
        }
        
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        
        return try decoder.decode(T.self, from: data)
    }
    
    // MARK: - 认证API
    
    func login(username: String, password: String) async throws -> Token {
        let body = try? JSONSerialization.data(withJSONObject: [
            "username": username,
            "password": password
        ])
        
        var urlComponents = URLComponents(string: "\(baseURL)/api/auth/login")!
        urlComponents.queryItems = [
            URLQueryItem(name: "username", value: username),
            URLQueryItem(name: "password", value: password)
        ]
        
        guard let url = urlComponents.url else {
            throw APIError.invalidURL
        }
        
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        
        let (data, response) = try await URLSession.shared.data(for: request)
        
        guard let httpResponse = response as? HTTPURLResponse,
              (200...299).contains(httpResponse.statusCode) else {
            throw APIError.unauthorized
        }
        
        return try JSONDecoder().decode(Token.self, from: data)
    }
    
    // MARK: - 合同API
    
    func getContracts(page: Int = 1, pageSize: Int = 20, search: String? = nil) async throws -> ContractListResponse {
        var components = URLComponents(string: "\(baseURL)/api/contracts")!
        var queryItems = [
            URLQueryItem(name: "page", value: "\(page)"),
            URLQueryItem(name: "page_size", value: "\(pageSize)")
        ]
        if let search = search, !search.isEmpty {
            queryItems.append(URLQueryItem(name: "search", value: search))
        }
        components.queryItems = queryItems
        
        return try await request(components.path + "?" + (components.query ?? ""))
    }
    
    func getContract(id: Int) async throws -> Contract {
        return try await request("/api/contracts/\(id)")
    }
    
    func deleteContract(id: Int) async throws {
        let _: EmptyResponse = try await request("/api/contracts/\(id)", method: "DELETE")
    }
    
    func reprocessContract(id: Int) async throws {
        let _: EmptyResponse = try await request("/api/contracts/\(id)/reprocess", method: "POST")
    }
    
    // MARK: - 统计API
    
    func getStats() async throws -> StatsSummary {
        return try await request("/api/stats/summary")
    }
    
    // MARK: - 上传
    
    func uploadContract(fileURL: URL) async throws -> UploadResponse {
        guard let url = URL(string: "\(baseURL)/api/contracts/upload") else {
            throw APIError.invalidURL
        }
        
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        
        if let token = authToken {
            request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        }
        
        let boundary = UUID().uuidString
        request.setValue("multipart/form-data; boundary=\(boundary)", forHTTPHeaderField: "Content-Type")
        
        var body = Data()
        
        // 添加文件数据
        let fileName = fileURL.lastPathComponent
        let mimeType = fileName.hasSuffix(".pdf") ? "application/pdf" : "text/plain"
        
        body.append("--\(boundary)\r\n".data(using: .utf8)!)
        body.append("Content-Disposition: form-data; name=\"file\"; filename=\"\(fileName)\"\r\n".data(using: .utf8)!)
        body.append("Content-Type: \(mimeType)\r\n\r\n".data(using: .utf8)!)
        body.append(try Data(contentsOf: fileURL))
        body.append("\r\n--\(boundary)--\r\n".data(using: .utf8)!)
        
        request.httpBody = body
        
        let (data, response) = try await URLSession.shared.data(for: request)
        
        guard let httpResponse = response as? HTTPURLResponse,
              (200...299).contains(httpResponse.statusCode) else {
            throw APIError.uploadFailed
        }
        
        return try JSONDecoder().decode(UploadResponse.self, from: data)
    }
}

// MARK: - 错误类型

enum APIError: Error, LocalizedError {
    case invalidURL
    case invalidResponse
    case httpError(Int)
    case serverError(String)
    case unauthorized
    case uploadFailed
    
    var errorDescription: String? {
        switch self {
        case .invalidURL: return "无效的URL"
        case .invalidResponse: return "无效的响应"
        case .httpError(let code): return "HTTP错误: \(code)"
        case .serverError(let message): return message
        case .unauthorized: return "未授权"
        case .uploadFailed: return "上传失败"
        }
    }
}

// MARK: - 空响应

struct EmptyResponse: Decodable {}
