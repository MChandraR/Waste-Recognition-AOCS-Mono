package com.wasterec.app.feature.training.view

import android.os.Build
import android.widget.Toast
import androidx.activity.compose.BackHandler
import androidx.annotation.RequiresApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.SliderDefaults.drawStopIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.constraintlayout.compose.ConstraintLayout
import com.patrykandpatrick.vico.compose.cartesian.CartesianChartHost
import com.patrykandpatrick.vico.compose.cartesian.axis.rememberBottom
import com.patrykandpatrick.vico.compose.cartesian.axis.rememberStart
import com.patrykandpatrick.vico.compose.cartesian.layer.rememberLineCartesianLayer
import com.patrykandpatrick.vico.compose.cartesian.rememberCartesianChart
import com.patrykandpatrick.vico.compose.cartesian.rememberVicoScrollState
import com.patrykandpatrick.vico.compose.cartesian.rememberVicoZoomState
import com.patrykandpatrick.vico.core.cartesian.axis.HorizontalAxis
import com.patrykandpatrick.vico.core.cartesian.axis.VerticalAxis
import com.wasterec.app.R
import com.wasterec.app.feature.training.ui.trainingColorList
import com.wasterec.app.feature.training.viewmodel.TrainingViewModel
import com.wasterec.app.model.Destination
import com.wasterec.app.shared.components.GifLoader
import com.wasterec.app.shared.components.MyButton
import com.wasterec.app.ui.color.ColorAsset
import com.wasterec.app.ui.theme.Typography
import kotlinx.coroutines.delay
import java.lang.Integer.max
@RequiresApi(Build.VERSION_CODES.O)
@Composable
fun TrainingView(
    trainingViewModel: TrainingViewModel?
){
    var loadIdx by remember{ mutableIntStateOf(1) }

    LaunchedEffect(Unit) {
        while (true) {
            loadIdx++
            loadIdx = max(1, loadIdx % 4)
            delay(1000)
        }
    }

    BackHandler() {
        trainingViewModel?.clearNavigationPathToHome()
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(Color.White)
            .padding(20.dp)
        ,
        verticalArrangement = Arrangement.Center,
        horizontalAlignment = Alignment.CenterHorizontally
    ){
        Spacer(Modifier.weight(1f))

        Text(
            "Training",
            fontSize = Typography.displayLarge.fontSize,
            fontWeight = FontWeight.Bold,
            color = ColorAsset.primaryBlue
        )

        Column(
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center,
            modifier = Modifier
                .padding(20.dp)
        ) {
            Column (
                verticalArrangement = Arrangement.Center,
                horizontalAlignment = Alignment.CenterHorizontally,
                modifier = Modifier
                    .padding(10.dp)
                    .background(
                    color = ColorAsset.primaryBlue05,
                    shape =  RoundedCornerShape(10.dp)
                )
            ){
                Text(
                    "${trainingViewModel?.modelAccuracy?.intValue?:0}%",
                    fontSize = Typography.displayLarge.fontSize * 1.5,
                    fontWeight = FontWeight.Bold,
                    color = ColorAsset.primaryBlue,
                    modifier = Modifier.padding(start = 30.dp, end = 30.dp, top = 20.dp)
                )
                Text("Akurasi lokal",
                    color = ColorAsset.primaryBlue,
                    modifier = Modifier.padding(bottom = 20.dp))
            }

        }

        Spacer(Modifier.weight(.1f))

        Column (verticalArrangement = Arrangement.spacedBy(10.dp)){
            Text(
                "Detail Dataset",
                fontSize = Typography.titleSmall.fontSize,
                fontWeight = FontWeight.Bold,
            )

            ConstraintLayout(
                modifier = Modifier
                    .background(
                        color = Color.Transparent,
                        shape = RoundedCornerShape(10)
                    )
                    .border(1.dp,ColorAsset.primaryBlue25, RoundedCornerShape(10))
                    .fillMaxWidth()
            ) {
                val (count, label ) = createRefs()

                Column(
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center,
                    modifier = Modifier
                        .padding(25.dp)
                        .constrainAs(count){
                            top.linkTo(parent.top)
                            bottom.linkTo(parent.bottom)
                            start.linkTo(parent.start)
                            end.linkTo(label.start)
                        }
                ) {
                    Text(
                        "${trainingViewModel?.totalDatasetCount?.intValue}",
                        fontSize = Typography.displayLarge.fontSize * 1.2,
                        fontWeight = FontWeight.Bold,
                        color = ColorAsset.primaryBlue
                    )
                    Text("Total Image",
                        color = ColorAsset.primaryBlue)
                }


                Row(
                    horizontalArrangement = Arrangement.spacedBy(5.dp),
                    modifier = Modifier
                        .constrainAs(label){
                            top.linkTo(parent.top,15.dp)
                            bottom.linkTo(parent.bottom, 15.dp)
                            end.linkTo(parent.end, 10.dp)
                        }
                ) {
                    Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
                        for(i in 0 ..< 3){
                            Box(modifier = Modifier.border(1.dp, trainingColorList.get(i), RoundedCornerShape(5.dp))){
                                Text("${trainingViewModel?.label?.get(i)?.padEnd(8)} : ${trainingViewModel?.totalLabelCount?.get(i)}", modifier = Modifier.padding(10.dp,8.dp), fontWeight = FontWeight.Bold, color = trainingColorList.get(i))
                            }
                        }
                    }

                    Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
                        for(i in 3 ..< 6){
                            Box(modifier = Modifier.border(1.dp, trainingColorList.get(i), RoundedCornerShape(5.dp))){
                                Text("${trainingViewModel?.label?.get(i)?.padEnd(8)} : ${trainingViewModel?.totalLabelCount?.get(i)}", modifier = Modifier.padding(10.dp,8.dp), fontWeight = FontWeight.Bold, color = trainingColorList.get(i))
                            }
                        }
                    }

                }
            }
        }

        if(trainingViewModel != null && !trainingViewModel.lossList.isEmpty()) {
            CartesianChartHost(
                modifier = Modifier.padding(top = 50.dp),
                chart = rememberCartesianChart(
                    rememberLineCartesianLayer(),
                    startAxis = VerticalAxis.rememberStart(),
                    bottomAxis = HorizontalAxis.rememberBottom(),
                ),
                modelProducer = trainingViewModel.modelProducer.value,
            )
        }else{
            GifLoader(R.drawable.neural_net, modifier = Modifier.padding(top = 30.dp))
        }

        Spacer(Modifier.weight(1f))

        if(trainingViewModel?.lossList?.isEmpty() == true){
            Text(
                "Memuat model"+".".repeat(loadIdx),
                fontSize = Typography.titleLarge.fontSize
            )
        }else {
            Text(
                "Loss : ${trainingViewModel?.currentLoss?.value}",
                fontSize = Typography.titleLarge.fontSize
            )
        }

        val aocsMessage = trainingViewModel?.aocsStatusMessage?.value
        if (!aocsMessage.isNullOrBlank()) {
            Text(
                text = aocsMessage,
                fontSize = Typography.bodyMedium.fontSize,
                color = ColorAsset.primaryBlue,
                textAlign = TextAlign.Center,
                modifier = Modifier.padding(top = 8.dp, start = 12.dp, end = 12.dp)
            )
            MyButton(
                enabled = true,
                onClick = {
                    trainingViewModel?.navHostController?.navigate(Destination.AOCSStatus)
                },
                modifier = Modifier.fillMaxWidth().padding(start = 20.dp, end = 20.dp, top = 8.dp)
            ) {
                Text(
                    text = "Lihat Status AOCS Detail",
                    modifier = Modifier.padding(10.dp)
                )
            }
        }


        Spacer(Modifier.weight(1f))

        Text(
            "Iterasi ${trainingViewModel?.currentEpoch?.value?:0}/${trainingViewModel?.modelConfig?.value?.epoch}",
            modifier = Modifier.fillMaxWidth(),
            textAlign = TextAlign.End,
            fontSize = Typography.bodyLarge.fontSize
        )

        LinearProgressIndicator(
            progress = { ((trainingViewModel?.currentEpoch?.value?: 0).toFloat() / ((trainingViewModel?.modelConfig?.value?.epoch?:1).toFloat())) },
            modifier = Modifier.fillMaxWidth().padding(vertical = 10.dp).height(10.dp),
            color = ColorAsset.primaryBlue,
            trackColor = ColorAsset.primaryBlue25,
            drawStopIndicator = {
                drawStopIndicator(Offset.Zero, 0.dp, Color.Transparent)
            }
        )

        MyButton(
            enabled = !(trainingViewModel?.isTraining?.value ?: true),
            onClick = {
                //trainingViewModel?.reInit() //THIS CAUSE DOUBLE LOCAL TRAINING
                trainingViewModel?.navigateToFinishTrainingView()
            },
            modifier = Modifier
                .fillMaxWidth()
        ) {
            Text("Selanjutnya",
                modifier = Modifier.padding(10.dp))
        }

        LaunchedEffect(Unit){
            val started = trainingViewModel?.reInit() ?: false
            if (started) {
                Toast.makeText(trainingViewModel?.app?.baseContext, "Training dengan total : ${trainingViewModel?.annotateViewModel?.datasetManager?.value?.getDataSize()}", Toast.LENGTH_SHORT).show()
            }
        }
    }
}

@RequiresApi(Build.VERSION_CODES.O)
@Preview(showBackground = true)
@Composable
fun TrainingViewPreview(){
    TrainingView(null)
}

