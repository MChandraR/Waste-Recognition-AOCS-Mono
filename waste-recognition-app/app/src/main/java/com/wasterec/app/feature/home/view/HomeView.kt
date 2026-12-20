package com.wasterec.app.feature.home.view

import android.os.Build
import androidx.annotation.RequiresApi
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.Orientation
import androidx.compose.foundation.gestures.scrollable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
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

    Column(
        modifier = modifier
            .fillMaxSize(),
        verticalArrangement = Arrangement.SpaceBetween
    ) {

        Column(
            modifier = Modifier
                .weight(1f)
                .fillMaxWidth()
                .padding(16.dp)
                .padding(horizontal = 20.dp)
                .scrollable(state = rememberScrollState(), orientation =  Orientation.Vertical),
            verticalArrangement = Arrangement.Top,
            horizontalAlignment = Alignment.CenterHorizontally
        ) {
            if(homeViewModel?.isUserAlreadyLoggedIn?.value == true) {
                Column(horizontalAlignment = Alignment.End, modifier = Modifier.fillMaxWidth()) {
                    Image(
                        painter = painterResource(R.drawable.outline_exit_to_app_24), "",
                        colorFilter = ColorFilter.tint(ColorAsset.primaryBlue),
                        modifier = Modifier.clickable {
                            homeViewModel?.logout()
                        }
                    )
                }
            }
            Spacer(modifier = Modifier.weight(1f))
            GifLoader(R.drawable.network)

//            Text(
//                "Waste Rec",
//                fontSize = Typography.displaySmall.fontSize,
//                fontFamily = Typography.titleLarge.fontFamily,
//                fontWeight = FontWeight.Bold,
//                color = ColorAsset.primaryBlue
//            )

            Spacer(modifier = Modifier.weight(1f))

            Text(
                "Statistik Global Model",
                textAlign = TextAlign.Start,
                fontSize = Typography.titleMedium.fontSize,
                fontWeight = FontWeight.Bold,
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(bottom = 10.dp),
                color = ColorAsset.darkBg75
            )

            Row(
                modifier = Modifier
                    .background(
                        color = ColorAsset.alpha5,
                        shape = RoundedCornerShape(10)
                    )
                    .fillMaxWidth()
                    .padding(10.dp),
                horizontalArrangement = Arrangement.SpaceAround
            ){
                Column(
                    modifier = Modifier
                        .weight(1f)
                ) {

                    Text(
                        "Model :",
                    )
                    Text(
                        (homeViewModel?.globalModelInfoModel?.value)?.model_name ?: "EfficientNet-B0" ,
                        fontWeight = FontWeight.Bold,
                        fontSize = Typography.titleSmall.fontSize,
                        modifier = Modifier
                            .padding(top=2.dp)
                            .padding(bottom = 20.dp),
                        color = ColorAsset.primaryBlue
                    )
                    Text(
                        "Akurasi :",
                    )
                    Text(
                        "%.2f".format(Locale.ROOT, (homeViewModel?.globalModelInfoModel?.value)?.accuracy?.toFloat()?.times(100f)) + "%",
                        fontWeight = FontWeight.Bold,
                        fontSize = Typography.titleLarge.fontSize,
                        modifier = Modifier
                            .padding(top=2.dp),
                        color = ColorAsset.primaryBlue
                    )
                }

                Column(
                    modifier = Modifier
                        .weight(1f)
                ) {
                    Text(
                        "Version :",
                    )
                    Text(
                        homeViewModel?.globalModelInfoModel?.value?.model_version ?: "",
                        fontWeight = FontWeight.Bold,
                        fontSize = Typography.titleSmall.fontSize,
                        modifier = Modifier
                            .padding(top=2.dp)
                            .padding(bottom = 20.dp),
                        color = ColorAsset.primaryBlue
                    )
                    Text(
                        "Terakhir Diperbarui :",
                    )
                    Text(
                        "${getDateTimeFromTimestamp(homeViewModel?.globalModelInfoModel?.value?.last_updated?.toLong() ?: 0L)?.format(
                            DateTimeFormatter.ofPattern("dd-MM-yyyy HH:mm"))}" ,
                        fontWeight = FontWeight.Bold,
                        fontSize = Typography.titleSmall.fontSize,
                        modifier = Modifier
                                 .padding(top=2.dp),
                        color = ColorAsset.primaryBlue
                    )
                }
            }

            Spacer(modifier = Modifier.weight(1f))

            Button(
                enabled = (homeViewModel?.isTrainingOpenForClient?.value ?: false) , //&& !homeViewModel.isThereRemainDataset.value,
                colors = ButtonDefaults.buttonColors(ColorAsset.primaryBlue),
                shape = RoundedCornerShape(10.dp),
                onClick = {
                    homeViewModel?.navHostController?.navigate(route = Destination.WeightLoading)
//                    dirichletDistribution.sampleDiscrete(100).forEachIndexed {  idx, dist ->
//                        println("Label ${homeViewModel?.datasetClassList[idx]?.className} : $dist")
//                        homeViewModel?.datasetClassList[idx]?.minimunCount = dist
//                        homeViewModel?.datasetClassList[idx]?.maximumCount = dist
//                    }
                },
                modifier = Modifier
                    .fillMaxWidth()
            ) {
                Text(
                    "Start Training",
                    fontSize = Typography.titleSmall.fontSize,
                    modifier = Modifier.padding(10.dp)
                )
            }

            if((homeViewModel?.isTrainingOpenForClient?.value ?: false) == false){
                Text("Anda sudah melakukan training sebelumnya, harap tunggu hingga ronde selanjutnya",
                    textAlign = TextAlign.Center,
                    fontSize = Typography.bodySmall.fontSize,
                    color = ColorAsset.primaryYellow,
                    modifier = Modifier.padding(vertical = 10.dp))
            }

            Spacer(modifier = Modifier.weight(1f))

            // --- Kartu Status AOCS (mirip gaya Global Model Info) ---
            if (aocsStatus != null) {
                Row(
                    modifier = Modifier
                        .background(
                            color = ColorAsset.alpha5,
                            shape = RoundedCornerShape(10)
                        )
                        .fillMaxWidth()
                        .padding(10.dp),
                    horizontalArrangement = Arrangement.SpaceAround
                ) {
                    Column(
                        modifier = Modifier.weight(1f)
                    ) {
                        Text(
                            text = "Status AOCS",
                            fontSize = Typography.titleSmall.fontSize,
                            fontWeight = FontWeight.Bold,
                            color = ColorAsset.primaryBlue,
                        )
                        Text(
                            text = "Ronde ${aocsStatus?.value?.round_number ?: 0}",
                            fontSize = Typography.bodySmall.fontSize,
                            color = ColorAsset.primaryBlue,
                        )
                    }

                    Column(
                        modifier = Modifier.weight(1f)
                    ) {
                        Text(
                            text = "Probabilitas",
                            fontSize = Typography.titleSmall.fontSize,
                            fontWeight = FontWeight.Bold,
                            color = ColorAsset.primaryBlue,
                        )
                        Text(
                            text = "${(aocsStatus?.value?.sampling_prob ?: 0f) * 100f}%",
                            fontSize = Typography.titleLarge.fontSize,
                            fontWeight = FontWeight.Bold,
                            color = ColorAsset.primaryBlue,
                        )
                    }

                    Column(
                        modifier = Modifier.weight(1f)
                    ) {
                        Text(
                            text = "Seleksi",
                            fontSize = Typography.titleSmall.fontSize,
                            fontWeight = FontWeight.Bold,
                            color = ColorAsset.primaryBlue,
                        )
                        Text(
                            text = if (aocsStatus.value?.selected == true) "Terpilih" else "Tidak Terpilih",
                            fontSize = Typography.bodySmall.fontSize,
                            fontWeight = FontWeight.Bold,
                            color = if (aocsStatus.value?.selected == true) ColorAsset.primaryGreen else ColorAsset.primaryRed,
                        )
                    }
                }
            } else if (aocsLoading.value) {
                Text(
                    text = "Memuat status AOCS...",
                    fontSize = Typography.bodySmall.fontSize,
                    color = ColorAsset.primaryBlue,
                    modifier = Modifier.padding(vertical = 10.dp)
                )
            }

            Spacer(modifier = Modifier.weight(1f))
        }


    }
}

@RequiresApi(Build.VERSION_CODES.O)
@Preview(showBackground = true)
@Composable
fun homeViewPreview(){
    HomeView(modifier = Modifier)
}