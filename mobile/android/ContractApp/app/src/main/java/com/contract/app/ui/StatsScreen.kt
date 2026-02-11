// StatsScreen.kt
// 统计页面

package com.contract.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.contract.app.model.StatsSummary
import com.contract.app.network.ApiClient
import kotlinx.coroutines.launch

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun StatsScreen() {
    var stats by remember { mutableStateOf<StatsSummary?>(null) }
    var isLoading by remember { mutableStateOf(true) }
    var errorMessage by remember { mutableStateOf("") }
    
    val scope = rememberCoroutineScope()
    
    LaunchedEffect(Unit) {
        scope.launch {
            try {
                stats = ApiClient.shared.getStats()
                isLoading = false
            } catch (e: Exception) {
                errorMessage = e.message ?: "加载失败"
                isLoading = false
            }
        }
    }
    
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("数据统计") }
            )
        }
    ) { padding ->
        if (isLoading) {
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(padding),
                contentAlignment = Alignment.Center
            ) {
                CircularProgressIndicator()
            }
        } else if (stats != null) {
            LazyColumn(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(padding),
                contentPadding = PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(16.dp)
            ) {
                // 统计卡片
                item {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        StatCard(
                            title = "合同总数",
                            value = "${stats!!.totalContracts}",
                            icon = Icons.Default.Description,
                            modifier = Modifier.weight(1f)
                        )
                        StatCard(
                            title = "总金额",
                            value = stats!!.totalAmount,
                            icon = Icons.Default.AttachMoney,
                            modifier = Modifier.weight(1f)
                        )
                    }
                }
                
                item {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        StatCard(
                            title = "平均置信度",
                            value = stats!!.avgConfidence,
                            icon = Icons.Default.CheckCircle,
                            modifier = Modifier.weight(1f)
                        )
                        StatCard(
                            title = "即将到期",
                            value = "${stats!!.expiringSoon}",
                            icon = Icons.Default.Warning,
                            highlight = stats!!.expiringSoon > 0,
                            modifier = Modifier.weight(1f)
                        )
                    }
                }
                
                // 状态分布
                if (stats!!.statusDistribution.isNotEmpty()) {
                    item {
                        DistributionCard(
                            title = "状态分布",
                            distribution = stats!!.statusDistribution
                        )
                    }
                }
                
                // 类型分布
                if (stats!!.typeDistribution.isNotEmpty()) {
                    item {
                        DistributionCard(
                            title = "类型分布",
                            distribution = stats!!.typeDistribution
                        )
                    }
                }
            }
        }
    }
}

@Composable
fun StatCard(
    title: String,
    value: String,
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    modifier: Modifier = Modifier,
    highlight: Boolean = false
) {
    Card(
        modifier = modifier,
        colors = CardDefaults.cardColors(
            containerColor = if (highlight) MorandiColors.Primary else MorandiColors.Surface
        ),
        elevation = CardDefaults.cardElevation(defaultElevation = 2.dp)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp),
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            Icon(
                imageVector = icon,
                contentDescription = null,
                tint = if (highlight) MorandiColors.OnPrimary else MorandiColors.Primary,
                modifier = Modifier.size(32.dp)
            )
            
            Spacer(modifier = Modifier.height(8.dp))
            
            Text(
                text = value,
                style = MaterialTheme.typography.headlineSmall,
                color = if (highlight) MorandiColors.OnPrimary else MorandiColors.OnPrimary
            )
            
            Text(
                text = title,
                style = MaterialTheme.typography.bodySmall,
                color = if (highlight) MorandiColors.OnPrimary.copy(alpha = 0.8f) 
                        else MaterialTheme.colorScheme.onSurface.copy(alpha = 0.6f)
            )
        }
    }
}

@Composable
fun DistributionCard(
    title: String,
    distribution: Map<String, Int>
) {
    Card(
        modifier = Modifier.fillMaxWidth(),
        elevation = CardDefaults.cardElevation(defaultElevation = 2.dp)
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp)
        ) {
            Text(
                text = title,
                style = MaterialTheme.typography.titleMedium
            )
            
            Spacer(modifier = Modifier.height(16.dp))
            
            distribution.entries.sortedByDescending { it.value }.forEach { (key, value) ->
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(vertical = 4.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Text(
                        text = key,
                        style = MaterialTheme.typography.bodyMedium,
                        modifier = Modifier.width(100.dp)
                    )
                    
                    // 进度条
                    val progress = value.toFloat() / (distribution.values.maxOrNull() ?: 1)
                    Box(
                        modifier = Modifier
                            .weight(1f)
                            .height(24.dp)
                            .clip(RoundedCornerShape(4.dp))
                            .background(MorandiColors.Background)
                    ) {
                        Box(
                            modifier = Modifier
                                .fillMaxHeight()
                                .fillMaxWidth(progress)
                                .clip(RoundedCornerShape(4.dp))
                                .background(MorandiColors.Primary)
                        )
                    }
                    
                    Spacer(modifier = Modifier.width(8.dp))
                    
                    Text(
                        text = "$value",
                        style = MaterialTheme.typography.bodyMedium,
                        color = MorandiColors.OnPrimary
                    )
                }
            }
        }
    }
}
