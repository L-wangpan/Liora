package com.lwangpan.liora.familyhub.data

import com.lwangpan.liora.familyhub.domain.FamilyHubSnapshot
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow

interface FamilyHubDataSource {
    suspend fun read(): FamilyHubSnapshot
    suspend fun write(snapshot: FamilyHubSnapshot)
}

class FamilyHubRepository(
    private val dataSource: FamilyHubDataSource,
) {
    private val snapshots = MutableStateFlow(FamilyHubSnapshot())

    fun observe(): Flow<FamilyHubSnapshot> = snapshots

    suspend fun load() {
        snapshots.value = dataSource.read()
    }

    suspend fun replace(snapshot: FamilyHubSnapshot) {
        val previous = snapshots.value
        snapshots.value = snapshot
        try {
            dataSource.write(snapshot)
        } catch (error: Exception) {
            snapshots.value = previous
            throw error
        }
    }
}
