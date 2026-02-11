// Contract.kt
// 合同数据模型

package com.contract.app.model

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class Contract(
    val id: Int,
    @SerialName("file_name")
    val fileName: String,
    @SerialName("contract_name")
    val contractName: String? = null,
    @SerialName("contract_type")
    val contractType: String? = null,
    @SerialName("party_a")
    val partyA: String? = null,
    @SerialName("party_b")
    val partyB: String? = null,
    @SerialName("total_amount")
    val totalAmount: String? = null,
    @SerialName("sign_date")
    val signDate: String? = null,
    @SerialName("end_date")
    val endDate: String? = null,
    val status: String,
    @SerialName("confidence_score")
    val confidenceScore: Double? = null,
    @SerialName("created_at")
    val createdAt: String,
    @SerialName("completed_at")
    val completedAt: String? = null
) {
    val displayName: String
        get() = contractName ?: fileName
    
    val formattedAmount: String
        get() = totalAmount?.let { "¥$it" } ?: "-"
    
    val confidencePercent: String
        get() = confidenceScore?.let { "${(it * 100).toInt()}%" } ?: "-"
    
    val statusText: String
        get() {
            if (endDate == null) return "未知"
            return try {
                val end = java.time.LocalDate.parse(endDate)
                val today = java.time.LocalDate.now()
                val diff = java.time.temporal.ChronoUnit.DAYS.between(today, end)
                when {
                    diff < 0 -> "已到期"
                    diff <= 30 -> "即将到期"
                    else -> "有效"
                }
            } catch (e: Exception) {
                "未知"
            }
        }
}

@Serializable
data class ContractListResponse(
    val items: List<Contract>,
    val total: Int,
    val page: Int,
    @SerialName("page_size")
    val pageSize: Int,
    @SerialName("total_pages")
    val totalPages: Int
)

@Serializable
data class StatsSummary(
    @SerialName("total_contracts")
    val totalContracts: Int,
    @SerialName("total_amount")
    val totalAmount: String,
    @SerialName("avg_confidence")
    val avgConfidence: String,
    @SerialName("expiring_soon")
    val expiringSoon: Int,
    @SerialName("status_distribution")
    val statusDistribution: Map<String, Int>,
    @SerialName("type_distribution")
    val typeDistribution: Map<String, Int>
)

@Serializable
data class Token(
    @SerialName("access_token")
    val accessToken: String,
    @SerialName("token_type")
    val tokenType: String,
    @SerialName("expires_in")
    val expiresIn: Int
)

@Serializable
data class UploadResponse(
    val success: Boolean,
    @SerialName("contract_id")
    val contractId: Int?,
    val message: String,
    val filename: String
)

@Serializable
data class ErrorResponse(
    val success: Boolean? = null,
    val error: ErrorDetail? = null
) {
    @Serializable
    data class ErrorDetail(
        val code: Int? = null,
        val message: String? = null
    )
}
