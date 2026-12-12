package com.wasterec.app.shared.components

import android.os.Build
import androidx.annotation.RequiresApi
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.wasterec.app.R
import com.wasterec.app.ui.color.ColorAsset
import com.wasterec.app.ui.theme.Typography

@RequiresApi(Build.VERSION_CODES.O)
@Composable
fun InfoView() {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(24.dp),
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Text(
            text = "Waste Recognition",
            fontSize = Typography.displayLarge.fontSize,
            fontWeight = FontWeight.Bold,
            color = ColorAsset.primaryBlue,
            textAlign = TextAlign.Center
        )

        Spacer(modifier = Modifier.height(16.dp))

        Text(
            text = "Author: Joshua Nicolas B.",
            fontSize = Typography.titleMedium.fontSize,
            fontWeight = FontWeight.Bold,
            color = ColorAsset.primaryBlue,
            textAlign = TextAlign.Center
        )

        Text(
            text = "Year: 2026",
            fontSize = Typography.titleMedium.fontSize,
            fontWeight = FontWeight.Bold,
            color = ColorAsset.primaryBlue,
            textAlign = TextAlign.Center
        )

        Spacer(modifier = Modifier.height(16.dp))

        Text(
            text = "Model: EfficientNet-B0, 6 Kategori Sampah",
            fontSize = Typography.bodyMedium.fontSize,
            color = ColorAsset.primaryBlue,
            textAlign = TextAlign.Center
        )

        Text(
            text = "Arsitektur: Federated Learning + AOCS",
            fontSize = Typography.bodyMedium.fontSize,
            color = ColorAsset.primaryBlue,
            textAlign = TextAlign.Center
        )

        Spacer(modifier = Modifier.height(16.dp))

        Text(
            text = "Data Latih: 2.500 citra (6 kelas)",
            fontSize = Typography.bodyMedium.fontSize,
            color = ColorAsset.primaryBlue,
            textAlign = TextAlign.Center
        )

        Text(
            text = "Data Uji: Terpisah (TrashNet)",
            fontSize = Typography.bodyMedium.fontSize,
            color = ColorAsset.primaryBlue,
            textAlign = TextAlign.Center
        )
    }
}