// ContractListScreen.kt
// 合同列表页面

package com.contract.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material.pullrefresh.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.contract.app.model.Contract
import com.contract.app.model.ContractListResponse
import com.contract.app.network.ApiClient
import kotlinx.coroutines.launch

@OptIn(ExperimentalMaterial3Api::class, ExperimentalMaterialApi::class)
@Composable
fun ContractListScreen(
    onNavigateToDetail: (Int) -> Unit,
    onNavigateToUpload: () -> Unit
) {
    var contracts by remember { mutableStateOf<List<Contract>>(emptyList()) }
    var isLoading by remember { mutableStateOf(true) }
    var errorMessage by remember { mutableStateOf("") }
    var searchQuery by remember { mutableStateOf("") }
    var currentPage by remember { mutableStateOf(1) }
    var totalPages by remember { mutableStateOf(1) }
    
    val scope = rememberCoroutineScope()
    val refreshState = rememberPullRefreshState(
        refreshing = isLoading,
        onRefresh = {
            scope.launch {
                currentPage = 1
                loadContracts(
                    page = 1,
                    search = searchQuery,
                    onSuccess = { response ->
                        contracts = response.items
                        totalPages = response.totalPages
                        isLoading = false
                    },
                    onError = { error ->
                        errorMessage = error
                        isLoading = false
                    }
                )
            }
        }
    )
    
    // 初始加载
    LaunchedEffect(Unit) {
        loadContracts(
            page = 1,
            search = searchQuery,
            onSuccess = { response ->
                contracts = response.items
                totalPages = response.totalPages
                isLoading = false
            },
            onError = { error ->
                errorMessage = error
                isLoading = false
            }
        )
    }
    
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("合同列表") },
                actions = {
                    IconButton(onClick = onNavigateToUpload) {
                        Icon(Icons.Default.Add, contentDescription = "上传")
                    }
                }
            )
        }
    ) { padding ->
        Box(
            modifier = Modifier
                .padding(padding)
                .pullRefresh(refreshState)
        ) {
            Column(
                modifier = Modifier.fillMaxSize()
            ) {
                // 搜索栏
                SearchBar(
                    query = searchQuery,
                    onQueryChange = { searchQuery = it },
                    onSearch = {
                        scope.launch {
                            currentPage = 1
                            isLoading = true
                            loadContracts(
                                page = 1,
                                search = searchQuery,
                                onSuccess = { response ->
                                    contracts = response.items
                                    totalPages = response.totalPages
                                    isLoading = false
                                },
                                onError = { error ->
                                    errorMessage = error
                                    isLoading = false
                                }
                            )
                        }
                    },
                    modifier = Modifier.padding(16.dp)
                )
                
                // 合同列表
                if (contracts.isEmpty() && !isLoading) {
                    EmptyState()
                } else {
                    LazyColumn(
                        modifier = Modifier.fillMaxSize(),
                        contentPadding = PaddingValues(horizontal = 16.dp, vertical = 8.dp),
                        verticalArrangement = Arrangement.spacedBy(12.dp)
                    ) {
                        items(contracts) { contract ->
                            ContractItem(
                                contract = contract,
                                onClick = { onNavigateToDetail(contract.id) }
                            )
                        }
                        
                        // 加载更多
                        if (currentPage < totalPages && !isLoading) {
                            item {
                                LaunchedEffect(Unit) {
                                    currentPage++
                                    loadContracts(
                                        page = currentPage,
                                        search = searchQuery,
                                        onSuccess = { response ->
                                            contracts = contracts + response.items
                                            isLoading = false
                                        },
                                        onError = { error ->
                                            errorMessage = error
                                            isLoading = false
                                        }
                                    )
                                }
                                Box(
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .padding(16.dp),
                                    contentAlignment = Alignment.Center
                                ) {
                                    CircularProgressIndicator()
                                }
                            }
                        }
                    }
                }
            }
            
            PullRefreshIndicator(
                refreshing = isLoading,
                state = refreshState,
                modifier = Modifier.align(Alignment.TopCenter)
            )
        }
    }
}

@Composable
fun SearchBar(
    query: String,
    onQueryChange: (String) -> Unit,
    onSearch: () -> Unit,
    modifier: Modifier = Modifier
) {
    OutlinedTextField(
        value = query,
        onValueChange = onQueryChange,
        placeholder = { Text("搜索合同...") },
        leadingIcon = {
            Icon(Icons.Default.Search, contentDescription = null)
        },
        trailingIcon = {
            if (query.isNotEmpty()) {
                IconButton(onClick = { onQueryChange("") }) {
                    Icon(Icons.Default.Clear, contentDescription = null)
                }
            }
        },
        singleLine = true,
        modifier = modifier.fillMaxWidth(),
        keyboardOptions = androidx.compose.foundation.text.KeyboardOptions(
            imeAction = androidx.compose.ui.text.input.ImeAction.Search
        ),
        keyboardActions = androidx.compose.foundation.text.KeyboardActions(
            onSearch = { onSearch() }
        )
    )
}

@Composable
fun ContractItem(
    contract: Contract,
    onClick: () -> Unit
) {
    Card(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick),
        elevation = CardDefaults.cardElevation(defaultElevation = 2.dp),
        colors = CardDefaults.cardColors(containerColor = MorandiColors.Surface)
    ) {
        Row(
            modifier = Modifier
                .padding(16.dp)
                .fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically
        ) {
            // 序号
            Text(
                text = "#${contract.id}",
                style = MaterialTheme.typography.bodySmall,
                color = MorandiColors.Primary,
                modifier = Modifier.width(50.dp)
            )
            
            Column(modifier = Modifier.weight(1f)) {
                // 合同名称
                Text(
                    text = contract.displayName,
                    style = MaterialTheme.typography.bodyLarge,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis
                )
                
                Spacer(modifier = Modifier.height(4.dp))
                
                // 甲方
                contract.partyA?.let { party ->
                    Text(
                        text = "甲方: $party",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurface.copy(alpha = 0.6f),
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                }
                
                Spacer(modifier = Modifier.height(8.dp))
                
                Row(
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    // 金额
                    Text(
                        text = contract.formattedAmount,
                        style = MaterialTheme.typography.titleMedium,
                        color = MorandiColors.OnPrimary
                    )
                    
                    Spacer(modifier = Modifier.weight(1f))
                    
                    // 状态标签
                    StatusBadge(status = contract.statusText)
                }
            }
        }
    }
}

@Composable
fun StatusBadge(status: String) {
    val (backgroundColor, textColor) = when (status) {
        "有效" -> MorandiColors.Secondary to MorandiColors.OnPrimary
        "即将到期" -> MorandiColors.Primary to MorandiColors.OnPrimary
        "已到期" -> androidx.compose.ui.graphics.Color(0xFFC5A899) to androidx.compose.ui.graphics.Color.White
        else -> androidx.compose.ui.graphics.Color.Gray to androidx.compose.ui.graphics.Color.White
    }
    
    Surface(
        color = backgroundColor,
        shape = RoundedCornerShape(4.dp)
    ) {
        Text(
            text = status,
            style = MaterialTheme.typography.labelSmall,
            color = textColor,
            modifier = Modifier.padding(horizontal = 8.dp, vertical = 4.dp)
        )
    }
}

@Composable
fun EmptyState() {
    Box(
        modifier = Modifier.fillMaxSize(),
        contentAlignment = Alignment.Center
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Icon(
                imageVector = Icons.Default.Description,
                contentDescription = null,
                modifier = Modifier.size(64.dp),
                tint = MorandiColors.Primary
            )
            Spacer(modifier = Modifier.height(16.dp))
            Text(
                text = "暂无合同",
                style = MaterialTheme.typography.bodyLarge,
                color = MaterialTheme.colorScheme.onSurface.copy(alpha = 0.6f)
            )
        }
    }
}

private suspend fun loadContracts(
    page: Int,
    search: String,
    onSuccess: (ContractListResponse) -> Unit,
    onError: (String) -> Unit
) {
    try {
        val response = ApiClient.shared.getContracts(
            page = page,
            search = search.ifEmpty { null }
        )
        onSuccess(response)
    } catch (e: Exception) {
        onError(e.message ?: "加载失败")
    }
}
