// MainActivity.kt
// 主Activity

package com.contract.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import com.contract.app.ui.*

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            ContractAppTheme {
                Surface(
                    modifier = Modifier.fillMaxSize(),
                    color = MaterialTheme.colorScheme.background
                ) {
                    ContractApp()
                }
            }
        }
    }
}

@Composable
fun ContractAppTheme(content: @Composable () -> Unit) {
    // 莫兰迪配色
    val colorScheme = lightColorScheme(
        primary = MorandiColors.Primary,
        onPrimary = MorandiColors.OnPrimary,
        secondary = MorandiColors.Secondary,
        background = MorandiColors.Background,
        surface = MorandiColors.Surface
    )
    
    MaterialTheme(
        colorScheme = colorScheme,
        content = content
    )
}

// 莫兰迪色系
object MorandiColors {
    val Primary = androidx.compose.ui.graphics.Color(0xFFC9B8B3)      // 粉色
    val OnPrimary = androidx.compose.ui.graphics.Color(0xFF3D3B3A)   // 深色文字
    val Secondary = androidx.compose.ui.graphics.Color(0xFFB5BFA9)   // 绿色
    val Background = androidx.compose.ui.graphics.Color(0xFFF5F3F0)  // 米色背景
    val Surface = androidx.compose.ui.graphics.Color(0xFFFFFFFF)     // 白色
    val Accent = androidx.compose.ui.graphics.Color(0xFFE8DED8)      // 浅粉
}
