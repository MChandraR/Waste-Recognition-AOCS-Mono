package com.wasterec.app

import android.app.Application
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.annotation.RequiresApi
import androidx.collection.floatListOf
import androidx.compose.runtime.Composable
import androidx.compose.runtime.MutableState
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.snapshots.SnapshotStateList
import androidx.compose.ui.tooling.preview.Preview
import androidx.lifecycle.viewmodel.compose.viewModel
import androidx.navigation.compose.rememberNavController
import com.wasterec.app.feature.anotate.factory.AnotateViewModelFactory
import com.wasterec.app.feature.anotate.viewmodel.AnnotateViewModel
import com.wasterec.app.feature.aocs_status.viewmodel_factory.AOCSStatusViewModelFactory
import com.wasterec.app.feature.classify.viewmodel.ClassifyViewModel
import com.wasterec.app.feature.classify.viewmodel.ClassifyViewModelFactory
import com.wasterec.app.feature.data_preprocessing.viewmodel.DataProcessingViewModel
import com.wasterec.app.feature.data_preprocessing.viewmodel_factory.DataProcessingViewModelFactory
import com.wasterec.app.feature.home.view_model_factory.HomeViewModelFactory
import com.wasterec.app.feature.home.viewmodel.HomeViewModel
import com.wasterec.app.feature.importdataset.data.DatasetClass
//import com.wasterec.app.feature.importdataset.data.datasetClassList
import com.wasterec.app.feature.importdataset.viewmodel.ImportDatasetViewModel
import com.wasterec.app.feature.importdataset.viewmodel_factory.ImportDatasetViewModelFactory
import com.wasterec.app.feature.importimage.viewmodel.ImportImageViewModel
import com.wasterec.app.feature.importimage.viewmodel_factory.ImportImageViewModelFactory
import com.wasterec.app.feature.login.factory.LoginViewModelFactory
import com.wasterec.app.feature.login.viewmodel.LoginViewModel
import com.wasterec.app.feature.modelload.factory.ModelLoadViewModelFactory
import com.wasterec.app.feature.modelload.viewmodel.ModelLoadViewModel
import com.wasterec.app.feature.navigation.view.NavigationView
import com.wasterec.app.feature.neural_search.NSViewModel
import com.wasterec.app.feature.neural_search.NSViewModelFactory
import com.wasterec.app.feature.training.viewmodel.FinishTrainingViewModel
import com.wasterec.app.feature.training.viewmodel.TrainingViewModel
import com.wasterec.app.feature.training.viewmodelfactory.FinishTrainingViewModelFactory
import com.wasterec.app.feature.training.viewmodelfactory.TrainingViewModelFactory
import com.wasterec.app.feature.training_history.viewmodel.TrainingHistoryViewModel
import com.wasterec.app.feature.training_history.viewmodel.TrainingHistoryViewModelFactory
import com.wasterec.app.feature.training_history_detail.viewmodel.TrainingHistoryDetailViewModel
import com.wasterec.app.feature.training_history_detail.viewmodel.TrainingHistoryDetailViewModelFactory
import com.wasterec.app.manager.DatasetManager
import com.wasterec.app.model.Destination
import com.wasterec.app.model.TrainingModel
import com.wasterec.app.model.domain.TrainingData
import com.wasterec.app.utils.CrashErrorHandler
import com.wasterec.app.utils.DirichletSampler
import com.wasterec.app.utils.format

class MainActivity : ComponentActivity() {

    @RequiresApi(Build.VERSION_CODES.O)
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        CrashErrorHandler.install(applicationContext)
        enableEdgeToEdge()

        val handler = Handler(Looper.getMainLooper())

        setContent {
            val navController = rememberNavController()
            val application: Application = this.applicationContext as Application
            val trainingData : SnapshotStateList<TrainingModel> = remember {mutableStateListOf()}
            val selectedLabelIndex : MutableState<Int> = remember {mutableStateOf(0)}

            val selectedTrainingData : MutableState<TrainingData> = remember {
                mutableStateOf(
                    TrainingData("", "", "", 0,listOf(),0F, listOf(), 0F, 0L, "", listOf(), 0, listOf(), "", 0F, 0F, 0F)
                )
            }
            val datasetManager: MutableState<DatasetManager> = remember { mutableStateOf(DatasetManager(mutableListOf()))}

            var datasetClassList : SnapshotStateList<DatasetClass> = remember {
                mutableStateListOf(
                    DatasetClass(
                        R.drawable.plastic_waste,
                        "Plastik",
                        0,
                        currentCount = 0,
                        maximumCount = 50
                    ),
                    DatasetClass(
                        R.drawable.paper_waste,
                        "Kertas",
                        0,
                        currentCount = 0,
                        maximumCount = 50
                    ),
                    DatasetClass(
                        R.drawable.glass_waste,
                        "Kaca",
                        0,
                        currentCount = 0,
                        maximumCount = 50
                    ),
                    DatasetClass(
                        R.drawable.metal_waste,
                        "Logam",
                        0,
                        currentCount = 0,
                        maximumCount = 50
                    ),
                    DatasetClass(
                        R.drawable.cardboard_waste,
                        "Kardus",
                        0,
                        currentCount = 0,
                        maximumCount = 50
                    ),
                    DatasetClass(
                        R.drawable.trash_waste,
                        "Sampah",
                        0,
                        currentCount = 0,
                        maximumCount = 50
                    ),
                )
            }

            val selectedLabel : MutableState<DatasetClass> = remember {mutableStateOf(
                datasetClassList[0]
            )}

            val importImageViewModel : ImportImageViewModel = viewModel(
                factory = ImportImageViewModelFactory(
                    application = application,
                    trainingData,
                    selectedLabelIndex,
                    datasetClassList,
                    selectedLabel
                )
            )

            val annotateViewModel : AnnotateViewModel = viewModel(
                factory = AnotateViewModelFactory(
                    application = application,
                    context = this,
                    navHostController = navController,
                    trainingData,
                    datasetManager
                )
            )

            val trainingViewModel : TrainingViewModel = viewModel(
                factory = TrainingViewModelFactory(
                    application = application,
                    context = this,
                    navHostController = navController,
                    annotateViewModel = annotateViewModel,
                    datasetManager = datasetManager
                )
            )

            val modelLoadViewModel: ModelLoadViewModel = viewModel(
                factory = ModelLoadViewModelFactory(
                    application = application,
                    context = this,
                    navHostController = navController
                )
            )

            val homeViewModel : HomeViewModel = viewModel(
                factory = HomeViewModelFactory(
                    application = application,
                    context = this,
                    datasetClassList = datasetClassList,
                    navHostController = navController
                )
            )

            val loginViewModel : LoginViewModel = viewModel(
                factory = LoginViewModelFactory(
                    app = application,
                    context = this,
                    navHostController = navController
                )
            )

            val importDatasetViewModel: ImportDatasetViewModel = viewModel(
                factory = ImportDatasetViewModelFactory(
                    application = application,
                    context = this,
                    navHostController = navController,
                    trainingData,
                    selectedLabelIndex,
                    selectedLabel,
                    datasetManager,
                    datasetClassList
                )
            )

            val datasetProcessingViewModel : DataProcessingViewModel = viewModel(
                factory = DataProcessingViewModelFactory(
                    application,
                    navController,
                    trainingData,
                    datasetManager
                )
            )

            val finishTrainingViewModel : FinishTrainingViewModel = viewModel(
                factory = FinishTrainingViewModelFactory(
                    application,
                    navController,
                    trainingData,
                    datasetManager
                )
            )

            val trainingHistoryViewModel : TrainingHistoryViewModel = viewModel(
                factory = TrainingHistoryViewModelFactory(
                    application,
                    navController,
                    selectedTrainingData
                )
            )

            val trainingHistoryDetailViewModel : TrainingHistoryDetailViewModel = viewModel(
                factory = TrainingHistoryDetailViewModelFactory(
                    application,
                    navController,
                    datasetClassList,
                    selectedTrainingData
                )
            )

            val nsViewModel : NSViewModel = viewModel(
                factory = NSViewModelFactory(application)
            )

            val classifyViewModel : ClassifyViewModel = viewModel(
                factory = ClassifyViewModelFactory(application, datasetClassList, navController)
            )

            val aocsStatusViewModelFactory = AOCSStatusViewModelFactory(
                application = application,
                context = this,
                navHostController = navController
            )

            //DebugView(this)
            NavigationView(
                this,
                navController,
                loginViewModel,
                homeViewModel,
                importDatasetViewModel,
                datasetProcessingViewModel,
                annotateViewModel,
                importImageViewModel,
                trainingViewModel,
                modelLoadViewModel,
                finishTrainingViewModel,
                trainingHistoryViewModel,
                trainingHistoryDetailViewModel,
                nsViewModel,
                classifyViewModel,
                aocsStatusViewModelFactory
            )




            handler.postDelayed({
                if (!isFinishing && !isDestroyed) {
                    navController.navigate(Destination.Home) {
                        popUpTo(navController.graph.startDestinationId) {
                            inclusive = true
                        }
                    }
                }
            }, 3000)
        }


    }


}


@Preview(showBackground = true)
@Composable
fun GreetingPreview() {
    MainActivity ()
}