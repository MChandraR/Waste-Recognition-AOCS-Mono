package com.wasterec.app.feature.aocs_status.viewmodel_factory

import android.app.Application
import android.content.Context
import androidx.lifecycle.ViewModel
import androidx.lifecycle.ViewModelProvider
import androidx.navigation.NavHostController
import com.wasterec.app.feature.aocs_status.viewmodel.AOCSStatusViewModel

class AOCSStatusViewModelFactory(
    val application: Application,
    val context: Context,
    val navHostController: NavHostController,
) : ViewModelProvider.Factory {
    override fun <T : ViewModel> create(modelClass: Class<T>): T {
        if (modelClass.isAssignableFrom(AOCSStatusViewModel::class.java)) {
            return AOCSStatusViewModel(
                application = application,
                context = context,
                navHostController = navHostController,
            ) as T
        }
        throw IllegalArgumentException("Incorrect view model class for aocs_status view model")
    }
}