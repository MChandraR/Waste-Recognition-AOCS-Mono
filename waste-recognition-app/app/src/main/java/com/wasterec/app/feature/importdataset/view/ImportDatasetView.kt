package com.wasterec.app.feature.importdataset.view

import android.net.Uri
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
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
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.withStyle
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import com.wasterec.app.feature.importdataset.components.LabelListCard
import com.wasterec.app.feature.importdataset.viewmodel.ImportDatasetViewModel
import com.wasterec.app.model.Destination
import com.wasterec.app.shared.components.AlertWithConfirmation
import com.wasterec.app.shared.components.MyButton
import com.wasterec.app.shared.components.SecondaryButton
import com.wasterec.app.ui.color.ColorAsset
import com.wasterec.app.ui.theme.Typography
import kotlinx.coroutines.Dispatchers

@Composable
fun ImportDatasetView(
    importDatasetViewModel: ImportDatasetViewModel? = null,
){
    val folderPickerLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.OpenDocumentTree()
    ) { treeUri: Uri? ->
        if (treeUri != null) {
            importDatasetViewModel?.importDatasetFromFolder(treeUri)
        }
    }

    val isImporting = importDatasetViewModel?.isImportingFromFolder?.value ?: false

    BackHandler() {
        importDatasetViewModel?.showCancelConfirmDialog?.value = true
    }

    LaunchedEffect(Dispatchers.IO) {
        importDatasetViewModel?.reInit()
        importDatasetViewModel?.getClassCount()
        importDatasetViewModel?.validateClassCount()
    }

    Box (modifier = Modifier.background(Color.White).fillMaxSize()){
        Column(
            modifier = Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
        ) {
            Spacer(modifier = Modifier.weight(.5f))

            Text(
                buildAnnotatedString {
                    append("Pilih")
                    withStyle(
                        style = SpanStyle(
                            fontSize = Typography.titleMedium.fontSize,
                            color = ColorAsset.primaryBlue,
                            fontWeight = FontWeight.Bold
                        )
                    ) {
                        append(" 100 ")
                    }
                    append("gambar sebagai dataset pelatihan")
                },
                fontSize = Typography.titleLarge.fontSize,
                textAlign = TextAlign.Center,
                modifier = Modifier.fillMaxWidth().padding(vertical = 20.dp)
            )
            Text(
                buildAnnotatedString {
                    append("Jumlah gambar dipilih ")
                    withStyle(
                        style = SpanStyle(
                            fontSize = Typography.titleLarge.fontSize,
                            fontWeight = FontWeight.Bold,
                            color = ColorAsset.primaryYellow
                        )
                    ) {
                        append("${importDatasetViewModel?.getTrainingDatasetCount() ?: 0}")
                    }
                    withStyle(
                        style = SpanStyle(
                            fontSize = Typography.titleMedium.fontSize,
                            fontWeight = FontWeight.Bold,
                            color = ColorAsset.primaryBlue
                        )
                    ) {
                        append("/100")
                    }
                },
                fontSize = Typography.titleMedium.fontSize,
                textAlign = TextAlign.Center,
                modifier = Modifier.fillMaxWidth()
            )

            Spacer(modifier = Modifier.height(12.dp))

            Column(
                verticalArrangement = Arrangement.spacedBy(10.dp),
                modifier = Modifier.padding(10.dp)
            ) {
                (importDatasetViewModel?.datasetClassList
                    ?: importDatasetViewModel?.datasetClassList)?.forEachIndexed { idx, value ->
                    LabelListCard(
                        value.className,
                        "(${(importDatasetViewModel?.classCount?.get(idx)) ?: 0} gambar)",
                        leadingIcon = value.icon,
                        modifier = Modifier.height(75.dp).clickable(enabled = !isImporting) {
                            importDatasetViewModel?.resetState()
                            importDatasetViewModel?.selectedLabel?.value = value
                            importDatasetViewModel?.selectedIndex?.value =
                                importDatasetViewModel.datasetClassList.indexOf(value)
                            importDatasetViewModel?.navHostController?.navigate(Destination.Import)
                        }
                    )
                }
            }

            Spacer(modifier = Modifier.weight(.5f))

            SecondaryButton(
                modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp).fillMaxWidth(),
                borderColor = ColorAsset.primaryBlue,
                contentColor = ColorAsset.primaryBlue,
                enabled = !isImporting,
                onClick = {
                    folderPickerLauncher.launch(null)
                }
            ) {
                Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.Center,
                    modifier = Modifier.padding(vertical = 8.dp)
                ) {
                    if (isImporting) {
                        CircularProgressIndicator(
                            modifier = Modifier.size(18.dp),
                            strokeWidth = 2.dp,
                            color = ColorAsset.primaryBlue
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text(
                            "Mengimpor dari Folder...",
                            fontSize = Typography.titleMedium.fontSize
                        )
                    } else {
                        Text(
                            "Import Dataset dari Folder",
                            fontSize = Typography.titleMedium.fontSize
                        )
                    }
                }
            }

            MyButton(
                modifier = Modifier.padding(10.dp).fillMaxWidth(),
                enabled = !isImporting //&& (((importDatasetViewModel?.trainignDataset?.size ?: 0) >= 100
                        && (( (importDatasetViewModel?.isClassCountMeetRequirement?.value
                    ?: true)) || false),
                onClick = {
                    importDatasetViewModel?.navHostController?.navigate(Destination.Annotate)
                }
            ) {
                Text(
                    "Selanjutnya",
                    fontSize = Typography.titleMedium.fontSize,
                    modifier = Modifier.padding(10.dp)
                )
            }

        }

        //Alert untuk konfirm ke user apakah ingin membatalkan training ?
        AlertWithConfirmation(
            title = "Batalkan Training",
            message = "Apakah anda yakin ingin membatalkan training?",
            showAlert = importDatasetViewModel?.showCancelConfirmDialog?.value  ?:  false,
            onCancel = {
                importDatasetViewModel?.cancelTrainingCancellation()
            },
            onConfirm = {
                importDatasetViewModel?.confirmTrainingCancellation()
            }
        )
    }
}

@Preview(showBackground = true)
@Composable
fun ImportDatasetViewPreview(){
    ImportDatasetView(null)
}