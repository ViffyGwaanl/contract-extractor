// ContractApp.kt
// 主应用组件

package com.contract.app.ui

import androidx.compose.foundation.layout.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import com.contract.app.network.ApiClient
import kotlinx.coroutines.launch

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ContractApp() {
    var isLoggedIn by remember { mutableStateOf(false) }
    var currentScreen by remember { mutableStateOf(Screen.Login) }
    
    if (!isLoggedIn) {
        LoginScreen(
            onLoginSuccess = { token ->
                ApiClient.shared.authToken = token
                isLoggedIn = true
                currentScreen = Screen.ContractList
            }
        )
    } else {
        MainScreen(
            currentScreen = currentScreen,
            onNavigate = { currentScreen = it },
            onLogout = {
                ApiClient.shared.authToken = null
                isLoggedIn = false
                currentScreen = Screen.Login
            }
        )
    }
}

sealed class Screen {
    object Login : Screen()
    object ContractList : Screen()
    object Stats : Screen()
    object Settings : Screen()
    object Upload : Screen()
    data class Detail(val contractId: Int) : Screen()
}

@Composable
fun MainScreen(
    currentScreen: Screen,
    onNavigate: (Screen) -> Unit,
    onLogout: () -> Unit
) {
    var selectedTab by remember { mutableStateOf(0) }
    val navItems = listOf("合同", "统计", "设置")
    
    Scaffold(
        bottomBar = {
            NavigationBar {
                navItems.forEachIndexed { index, label ->
                    NavigationBarItem(
                        selected = selectedTab == index,
                        onClick = { selectedTab = index },
                        label = { Text(label) },
                        icon = {
                            when (index) {
                                0 -> Icon(Icons.Default.DocumentScanner, contentDescription = null)
                                1 -> Icon(Icons.Default.PieChart, contentDescription = null)
                                2 -> Icon(Icons.Default.Settings, contentDescription = null)
                            }
                        }
                    )
                }
            }
        )
    ) { padding ->
        Box(modifier = Modifier.padding(padding)) {
            when (selectedTab) {
                0 -> ContractListScreen(
                    onNavigateToDetail = { onNavigate(Screen.Detail(it)) },
                    onNavigateToUpload = { onNavigate(Screen.Upload) }
                )
                1 -> StatsScreen()
                2 -> SettingsScreen(onLogout = onLogout)
            }
        }
    }
}
