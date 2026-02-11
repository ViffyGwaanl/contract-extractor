// ApiClient.kt
// 网络请求客户端

package com.contract.app.network

import com.contract.app.model.*
import io.ktor.client.*
import io.ktor.client.call.*
import io.ktor.client.plugins.contentnegotiation.*
import io.ktor.client.request.*
import io.ktor.client.request.forms.*
import io.ktor.http.*
import io.ktor.serialization.kotlinx.json.*
import kotlinx.serialization.json.Json
import java.io.File

class ApiClient {
    private val client = HttpClient {
        install(ContentNegotiation) {
            json(Json {
                ignoreUnknownKeys = true
                isLenient = true
            })
        }
    }
    
    var baseUrl: String = "http://localhost:8080"
    var authToken: String? = null
    
    // 认证
    suspend fun login(username: String, password: String): Token {
        return client.submitForm(
            url = "$baseUrl/api/auth/login",
            formParameters = parameters {
                append("username", username)
                append("password", password)
            }
        ) {
            method = HttpMethod.Post
        }.body()
    }
    
    // 获取合同列表
    suspend fun getContracts(
        page: Int = 1,
        pageSize: Int = 20,
        search: String? = null
    ): ContractListResponse {
        return client.get("$baseUrl/api/contracts") {
            authToken?.let { header("Authorization", "Bearer $it") }
            parameter("page", page)
            parameter("page_size", pageSize)
            search?.let { parameter("search", it) }
        }.body()
    }
    
    // 获取合同详情
    suspend fun getContract(id: Int): Contract {
        return client.get("$baseUrl/api/contracts/$id") {
            authToken?.let { header("Authorization", "Bearer $it") }
        }.body()
    }
    
    // 删除合同
    suspend fun deleteContract(id: Int) {
        client.delete("$baseUrl/api/contracts/$id") {
            authToken?.let { header("Authorization", "Bearer $it") }
        }
    }
    
    // 重新处理
    suspend fun reprocessContract(id: Int) {
        client.post("$baseUrl/api/contracts/$id/reprocess") {
            authToken?.let { header("Authorization", "Bearer $it") }
        }
    }
    
    // 获取统计
    suspend fun getStats(): StatsSummary {
        return client.get("$baseUrl/api/stats/summary") {
            authToken?.let { header("Authorization", "Bearer $it") }
        }.body()
    }
    
    // 上传合同
    suspend fun uploadContract(file: File): UploadResponse {
        return client.submitFormWithBinaryData(
            url = "$baseUrl/api/contracts/upload",
            formData = formData {
                append("file", file.readBytes(), Headers.build {
                    append(HttpHeaders.ContentDisposition, "filename=\"${file.name}\"")
                })
            }
        ) {
            authToken?.let { header("Authorization", "Bearer $it") }
        }.body()
    }
    
    companion object {
        val shared = ApiClient()
    }
}
