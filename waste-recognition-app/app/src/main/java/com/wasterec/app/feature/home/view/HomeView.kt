package com.wasterec.app.feature.home.view

import android.os.Build
import androidx.annotation.RequiresApi
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import com.wasterec.app.R
import com.wasterec.app.feature.home.viewmodel.HomeViewModel
import com.wasterec.app.manager.TrainingWorkerManager
import com.wasterec.app.model.Destination
import com.wasterec.app.model.api_response.aocs.AOCSClientStatusResponse
import com.wasterec.app.repositories.AOCSRepository
import com.wasterec.app.shared.components.GifLoader
import com.wasterec.app.ui.color.ColorAsset
import com.wasterec.app.ui.theme.Typography
import com.wasterec.app.utils.DirichletDistribution
import com.wasterec.app.utils.getDateTimeFromTimestamp
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.ui.platform.LocalContext
import java.time.format.DateTimeFormatter
import java.util.Locale

@RequiresApi(Build.VERSION_CODES.O)
@Composable
fun HomeView(
    homeViewModel: HomeViewModel? = null,
    modifier: Modifier
){

    val dirichletDistribution = DirichletDistribution(6,200.0)

    // --- State untuk Status AOCS (tampilkan di card kecil di halaman utama) ---
    val context = LocalContext.current
    val aocsRepository = AOCSRepository(context = context)
    var aocsStatus = remember { mutableStateOf<AOCSClientStatusResponse?>(null) }
    var aocsLoading = remember { mutableStateOf(true) }

    LaunchedEffect(Unit) {
        TrainingWorkerManager.resetSessionForNextTraining()
        homeViewModel?.getGlobalModelInfo()
        homeViewModel?.getTrainingStatusForClient()
        homeViewModel?.checkIfUserLoggedIn()
//        homeViewModel?.checkRemainTrainingData()
        homeViewModel?.checkIfTheresDatasetRemain()

        // Muat status AOCS untuk ditampilkan di card kecil
        try {
            val status = aocsRepository.getStatusSync()
            aocsStatus.value = status
        } catch (e: Exception) {
            aocsStatus.value = null
        } finally {
            aocsLoading.value = false
        }
    }

    val rawAccuracy = (homeViewModel?.globalModelInfoModel?.value)?.accuracy?.toFloatOrNull() ?: 0f
    val accuracyFraction = rawAccuracy.coerceIn(0f, 1f)
    val accuracyPercentText = "%.2f".format(Locale.ROOT, rawAccuracy * 100f) + "%"
    val modelName = (homeViewModel?.globalModelInfoModel?.value)?.model_name?.ifBlank { "EfficientNetB0" } ?: "EfficientNetB0"
    val modelVersion = homeViewModel?.globalModelInfoModel?.value?.model_version?.ifBlank { "1.0.0" } ?: "1.0.0"
    val lastUpdatedText = getDateTimeFromTimestamp(
        homeViewModel?.globalModelInfoModel?.value?.last_updated?.toLongOrNull() ?: 0L
    )?.format(DateTimeFormatter.ofPattern("dd-MM-yyyy HH:mm")) ?: "-"

    Column(
        modifier = modifier
            .fillMaxSize()
            .background(Color.White),
        verticalArrangement = Arrangement.SpaceBetween
    ) {
        Column(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 20.dp, vertical = 16.dp),
            verticalArrangement = Arrangement.Top,
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            // Top Bar: WasteRec + Logout button
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(bottom = 12.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "WasteRec",
                    fontSize = Typography.titleLarge.fontSize,
                    fontWeight = FontWeight.Bold,
                    color = ColorAsset.darkBg75
                )

                if (homeViewModel?.isUserAlreadyLoggedIn?.value == true) {
                    Box(
                        modifier = Modifier
                            .size(40.dp)
                            .border(1.dp, ColorAsset.grey300, RoundedCornerShape(12.dp))
                            .clickable { homeViewModel.logout() },
                        contentAlignment = Alignment.Center
                    ) {
                        Image(
                            painter = painterResource(R.drawable.outline_exit_to_app_24),
                            contentDescription = "Logout",
                            colorFilter = ColorFilter.tint(ColorAsset.darkBg75),
                            modifier = Modifier.size(20.dp)
                        )
                    }
                }
            }

            // Hero Illustration
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(vertical = 8.dp),
                contentAlignment = Alignment.Center
            ) {
//                GifLoader(R.drawable.network, modifier = Modifier.size(180.dp))
                Image(painter = painterResource(R.drawable.app_logo), contentDescription = "App icon",  modifier = Modifier.size(180.dp))

            }

            Spacer(modifier = Modifier.weight(.5f))

            // Section Title
            Text(
                text = "Statistik Global Model",
                textAlign = TextAlign.Start,
                fontSize = Typography.titleMedium.fontSize,
                fontWeight = FontWeight.Bold,
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(bottom = 10.dp),
                color = ColorAsset.darkBg75
            )

            // Global Model Card
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(Color.White, RoundedCornerShape(16.dp))
                    .border(1.dp, ColorAsset.grey300, RoundedCornerShape(16.dp))
                    .padding(16.dp)
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.Bottom
                ) {
                    Column {
                        Text(
                            text = "Akurasi",
                            fontSize = Typography.bodySmall.fontSize,
                            color = ColorAsset.grey600
                        )
                        Text(
                            text = accuracyPercentText,
                            fontSize = Typography.displaySmall.fontSize,
                            fontWeight = FontWeight.Bold,
                            color = ColorAsset.primaryBlue
                        )
                    }

                    Column(horizontalAlignment = Alignment.End) {
                        Text(
                            text = "Version",
                            fontSize = Typography.bodySmall.fontSize,
                            color = ColorAsset.grey600
                        )
                        Text(
                            text = modelVersion,
                            fontSize = Typography.titleMedium.fontSize,
                            fontWeight = FontWeight.Bold,
                            color = ColorAsset.darkBg75
                        )
                    }
                }

                Spacer(modifier = Modifier.height(10.dp))

                LinearProgressIndicator(
                    progress = { accuracyFraction },
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(6.dp)
                        .clip(RoundedCornerShape(999.dp)),
                    color = ColorAsset.primaryBlue,
                    trackColor = ColorAsset.grey300
                )

                HorizontalDivider(
                    modifier = Modifier.padding(vertical = 14.dp),
                    thickness = 1.dp,
                    color = ColorAsset.grey300
                )

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = "Model",
                            fontSize = Typography.bodySmall.fontSize,
                            color = ColorAsset.grey600
                        )
                        Spacer(modifier = Modifier.height(2.dp))
                        Text(
                            text = modelName,
                            fontSize = Typography.titleSmall.fontSize,
                            fontWeight = FontWeight.Bold,
                            color = ColorAsset.darkBg75
                        )
                    }

                    Box(
                        modifier = Modifier
                            .width(1.dp)
                            .height(32.dp)
                            .background(ColorAsset.grey300)
                    )

                    Column(
                        modifier = Modifier
                            .weight(1f)
                            .padding(start = 16.dp)
                    ) {
                        Text(
                            text = "Terakhir Diperbarui",
                            fontSize = Typography.bodySmall.fontSize,
                            color = ColorAsset.grey600
                        )
                        Spacer(modifier = Modifier.height(2.dp))
                        Text(
                            text = lastUpdatedText,
                            fontSize = Typography.titleSmall.fontSize,
                            fontWeight = FontWeight.Bold,
                            color = ColorAsset.darkBg75
                        )
                    }
                }
            }

            Spacer(modifier = Modifier.weight(.5f))

            // Start Training Button
            Button(
                enabled = (homeViewModel?.isTrainingOpenForClient?.value ?: false),
                colors = ButtonDefaults.buttonColors(ColorAsset.primaryBlue),
                shape = RoundedCornerShape(12.dp),
                onClick = {
                    homeViewModel?.navHostController?.navigate(route = Destination.WeightLoading)
                },
                modifier = Modifier.fillMaxWidth()
            ) {
                Text(
                    "Start Training",
                    fontSize = Typography.titleSmall.fontSize,
                    fontWeight = FontWeight.SemiBold,
                    modifier = Modifier.padding(vertical = 8.dp)
                )
            }

            if ((homeViewModel?.isTrainingOpenForClient?.value ?: false) == false) {
                Text(
                    "Anda sudah melakukan training sebelumnya, harap tunggu hingga ronde selanjutnya",
                    textAlign = TextAlign.Center,
                    fontSize = Typography.bodySmall.fontSize,
                    color = ColorAsset.primaryYellow,
                    modifier = Modifier.padding(top = 8.dp)
                )
            }

            Spacer(modifier = Modifier.height(16.dp))

            // AOCS Status Card (3 columns)
            if (aocsStatus != null) {
                val statusVal = aocsStatus.value
                val isSelected = statusVal?.selected == true
                val probText = "%.1f".format(Locale.ROOT, (statusVal?.sampling_prob ?: 0f) * 100f) + "%"
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .background(Color.White, RoundedCornerShape(14.dp))
                        .border(1.dp, ColorAsset.grey300, RoundedCornerShape(14.dp))
                        .clickable {
                            homeViewModel?.navHostController?.navigate(Destination.AOCSStatus)
                        }
                        .padding(horizontal = 16.dp, vertical = 14.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(modifier = Modifier.weight(1f)) {
                        Text(
                            text = "Status AOCS",
                            fontSize = Typography.bodySmall.fontSize,
                            color = ColorAsset.grey600
                        )
                        Spacer(modifier = Modifier.height(2.dp))
                        Text(
                            text = "Ronde ${statusVal?.round_number ?: 0}",
                            fontSize = Typography.titleSmall.fontSize,
                            fontWeight = FontWeight.Bold,
                            color = ColorAsset.darkBg75
                        )
                    }

                    Box(
                        modifier = Modifier
                            .width(1.dp)
                            .height(30.dp)
                            .background(ColorAsset.grey300)
                    )

                    Column(
                        modifier = Modifier
                            .weight(1f)
                            .padding(horizontal = 12.dp)
                    ) {
                        Text(
                            text = "Probabilitas",
                            fontSize = Typography.bodySmall.fontSize,
                            color = ColorAsset.grey600
                        )
                        Spacer(modifier = Modifier.height(2.dp))
                        Text(
                            text = probText,
                            fontSize = Typography.titleSmall.fontSize,
                            fontWeight = FontWeight.Bold,
                            color = ColorAsset.darkBg75
                        )
                    }

                    Box(
                        modifier = Modifier
                            .width(1.dp)
                            .height(30.dp)
                            .background(ColorAsset.grey300)
                    )

                    Column(
                        modifier = Modifier
                            .weight(1f)
                            .padding(start = 12.dp)
                    ) {
                        Text(
                            text = "Seleksi",
                            fontSize = Typography.bodySmall.fontSize,
                            color = ColorAsset.grey600
                        )
                        Spacer(modifier = Modifier.height(4.dp))
                        Box(
                            modifier = Modifier
                                .background(
                                    color = if (isSelected) ColorAsset.primaryGreen.copy(alpha = 0.12f)
                                    else ColorAsset.primaryRed.copy(alpha = 0.12f),
                                    shape = RoundedCornerShape(6.dp)
                                )
                                .padding(horizontal = 8.dp, vertical = 2.dp)
                        ) {
                            Text(
                                text = if (isSelected) "Terpilih" else "Tidak Terpilih",
                                fontSize = Typography.bodySmall.fontSize,
                                fontWeight = FontWeight.SemiBold,
                                color = if (isSelected) ColorAsset.primaryGreen else ColorAsset.primaryRed
                            )
                        }
                    }
                }
                Spacer(modifier = Modifier.weight(.5f))

            } else if (aocsLoading.value) {
                Text(
                    text = "Memuat status AOCS...",
                    fontSize = Typography.bodySmall.fontSize,
                    color = ColorAsset.primaryBlue,
                    modifier = Modifier.padding(vertical = 10.dp)
                )
            }
        }
    }
}

@RequiresApi(Build.VERSION_CODES.O)
@Preview(showBackground = true)
@Composable
fun homeViewPreview(){
    HomeView(modifier = Modifier)
}