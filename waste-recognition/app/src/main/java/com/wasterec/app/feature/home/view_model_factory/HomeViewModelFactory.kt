package com.wasterec.app.feature.home.view_model_factory

import android.app.Application
import android.content.Context
import androidx.compose.runtime.snapshots.SnapshotStateList
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.navigation.NavHostController
import com.wasterec.app.feature.home.viewmodel.HomeViewModel
import com.wasterec.app.feature.importdataset.data.DatasetClass

class HomeViewModelFactory(
    val application: Application,
    val navHostController: NavHostController,
    val datasetClassList : SnapshotStateList<DatasetClass>,
    val context: Context,
) : ViewModelProvider.Factory {
    override fun <T : ViewModel> create(modelClass: Class<T>): T {
        if(modelClass.isAssignableFrom(HomeViewModel::class.java)){
            return HomeViewModel( navHostController, datasetClassList, application) as T
        }
        throw IllegalArgumentException("Wrong viewmodel class for homw view model")
    }
}