package com.wasterec.app.feature.aocs_status.view

import android.os.Build
import androidx.annotation.RequiresApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.wasterec.app.R
import com.wasterec.app.feature.aocs_status.viewmodel.AOCSStatusViewModel
import com.wasterec.app.shared.components.MyButton
import com.wasterec.app.shared.components.SecondaryButton
import com.wasterec.app.ui.color.ColorAsset
import com.wasterec.app.ui.theme.Typography

@RequiresApi(Build.VERSION_CODES.O)
@Composable
fun AOCSStatusView(aocsStatusViewModel: AOCSStatusViewModel) {
    var showDialog = remember { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        aocsStatusViewModel.loadAOCSStatus()
    }

    Column(
        modifier = Modifier
            .fillMaxWidth()
            .padding(20.dp)
            .background(Color.White),
        verticalArrangement = Arrangement.spacedBy(16.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Text(
            text = "Status Pemilihan Klien (AOCS)",
            fontSize = Typography.displayLarge.fontSize,
            fontWeight = FontWeight.Bold,
            color = ColorAsset.primaryBlue,
        )

        Spacer(Modifier.height(8.dp))

        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp)
                .background(ColorAsset.primaryBlue05)
                .border(1.dp, ColorAsset.primaryBlue25, RoundedCornerShape(12.dp)),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Text(
                    text = "ID Klien / Ronde",
                    fontSize = Typography.titleMedium.fontSize,
                    fontWeight = FontWeight.Bold,
                    color = ColorAsset.primaryBlue,
                )
                Text(
                    text = "#${aocsStatusViewModel.roundNumber}",
                    fontSize = Typography.titleMedium.fontSize,
                    fontWeight = FontWeight.Bold,
                    color = ColorAsset.primaryBlue,
                )
            }
            Text(
                text = aocsStatusViewModel.clientId.value,
                fontSize = Typography.bodyLarge.fontSize,
                color = ColorAsset.primaryBlue,
            )
        }

        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp)
                .background(ColorAsset.primaryBlue05)
                .border(1.dp, ColorAsset.primaryBlue25, RoundedCornerShape(12.dp)),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Text(
                text = "Probabilitas Pengiriman",
                fontSize = Typography.titleMedium.fontSize,
                fontWeight = FontWeight.Bold,
                color = ColorAsset.primaryBlue,
            )
            Text(
                text = "${aocsStatusViewModel.getProbabilityPercent()}%",
                fontSize = Typography.displayLarge.fontSize * 1.5,
                fontWeight = FontWeight.Bold,
                color = ColorAsset.primaryBlue,
            )
            LinearProgressIndicator(
                progress = { aocsStatusViewModel.samplingProbability.value.coerceIn(0f, 1f) },
                modifier = Modifier.fillMaxWidth().height(8.dp),
                color = ColorAsset.primaryBlue,
                trackColor = ColorAsset.primaryBlue25,
            )
        }

        Column(
            modifier = Modifier
                .fillMaxWidth()
                .padding(16.dp)
                .background(if (aocsStatusViewModel.isSelected.value) ColorAsset.primaryBlue05 else ColorAsset.grey100)
                .border(
                    1.dp,
                    if (aocsStatusViewModel.isSelected.value) ColorAsset.primaryBlue25 else ColorAsset.grey300,
                    RoundedCornerShape(12.dp)
                ),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Text(
                text = if (aocsStatusViewModel.isSelected.value) "Klien Terpilih" else "Tidak Terpilih",
                fontSize = Typography.titleMedium.fontSize,
                fontWeight = FontWeight.Bold,
                color = if (aocsStatusViewModel.isSelected.value) ColorAsset.primaryBlue else ColorAsset.grey600,
            )
            Text(
                text = if (aocsStatusViewModel.isSelected.value) {
                    if (aocsStatusViewModel.weightUploaded.value) "Pembaruan terkirim" else "Menunggu pengiriman pembaruan"
                } else {
                    "Bobot tidak diunggah (hemat komunikasi)."
                },
                fontSize = Typography.bodyMedium.fontSize,
                color = ColorAsset.primaryBlue,
            )
        }

        if (aocsStatusViewModel.errorMessage.value.isNotEmpty()) {
            Text(
                text = aocsStatusViewModel.errorMessage.value,
                fontSize = Typography.bodySmall.fontSize,
                color = Color.Red,
            )
        }

        Spacer(Modifier.height(8.dp))

        MyButton(
            enabled = aocsStatusViewModel.isSelected.value,
            onClick = {
                showDialog.value = true
            },
            modifier = Modifier.fillMaxWidth()
        ) {
            Text(
                text = "Lihat Hasil Pelatihan",
                modifier = Modifier.padding(10.dp),
            )
        }

        SecondaryButton(
            onClick = {
                aocsStatusViewModel.loadAOCSStatus()
            },
            modifier = Modifier.fillMaxWidth()
        ) {
            Text(
                text = "Refresh Status",
                modifier = Modifier.padding(10.dp),
            )
        }
    }
}