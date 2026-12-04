package com.zoeswellmark.kernel.ui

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
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.zoeswellmark.kernel.AutonomyKernel
import com.zoeswellmark.kernel.MicroLogRecord
import com.zoeswellmark.kernel.OfflineLogCache
import com.zoeswellmark.kernel.P8Result
import java.io.File

enum class Am1QualityStatus(val label: String) {
    GOOD("GOOD"),
    WARN("WARN"),
    OFFLINE("OFFLINE")
}

data class CartTabletState(
    val phase: String = "IDLE",
    val sessionCount: Int = 0,
    val blockCount: Int = 0,
    val instabilityCount: Int = 0,
    val activeBlock: Boolean = false,
    val am1Quality: Am1QualityStatus = Am1QualityStatus.GOOD,
    val offlineFallbackActive: Boolean = false,
    val latestP8: P8Result? = null,
    val latestMicroLog: String = "",
    val cachedRecords: List<MicroLogRecord> = emptyList()
)

class CartTabletController(
    private val cache: OfflineLogCache? = null
) {
    fun initialState(): CartTabletState {
        val goldenBytes = byteArrayOf(
            0x0A, 0x00, 51, 102, 128.toByte(), 166.toByte(), 179.toByte(),
            204.toByte(), 230.toByte(), 26, 153.toByte(), 191.toByte()
        )
        val p8 = AutonomyKernel.evalP8(goldenBytes)
        val logLine = AutonomyKernel.formatLogLine("golden10", "vector_v1", "canonical_check", p8)
        val cached = cache?.loadAll().orEmpty()
        return CartTabletState(
            phase = "IDLE",
            am1Quality = if (cached.isEmpty()) Am1QualityStatus.GOOD else Am1QualityStatus.GOOD,
            offlineFallbackActive = cache == null,
            latestP8 = p8,
            latestMicroLog = logLine,
            cachedRecords = cached
        )
    }

    fun onStartSession(state: CartTabletState): CartTabletState {
        return state.copy(
            phase = "ACTIVE_SESSION",
            sessionCount = state.sessionCount + 1,
            activeBlock = true,
            am1Quality = Am1QualityStatus.GOOD
        )
    }

    fun onEndBlock(state: CartTabletState): CartTabletState {
        val preservedQuality = if (state.am1Quality == Am1QualityStatus.WARN || state.phase == "INSTABILITY_FLAGGED") {
            Am1QualityStatus.WARN
        } else {
            Am1QualityStatus.GOOD
        }
        return state.copy(
            phase = "BLOCK_COMPLETE",
            blockCount = state.blockCount + 1,
            activeBlock = false,
            am1Quality = preservedQuality
        )
    }

    fun onEndSession(state: CartTabletState): CartTabletState {
        val p8 = state.latestP8
        var updatedCache = state.cachedRecords
        var microLog = state.latestMicroLog
        var offlineFallback = state.offlineFallbackActive

        if (p8 != null) {
            val sesId = "cart_s${state.sessionCount}_b${state.blockCount}"
            microLog = AutonomyKernel.formatLogLine("subj07", sesId, "cart_tablet", p8)
            val parsed = AutonomyKernel.parseLogLine(microLog)
            updatedCache = updatedCache + parsed
            try {
                cache?.appendLine(microLog)
            } catch (_: Exception) {
                offlineFallback = true
            }
        }

        return state.copy(
            phase = "SESSION_ENDED",
            activeBlock = false,
            latestMicroLog = microLog,
            cachedRecords = updatedCache,
            offlineFallbackActive = offlineFallback
        )
    }

    fun onInstability(state: CartTabletState): CartTabletState {
        return state.copy(
            phase = "INSTABILITY_FLAGGED",
            instabilityCount = state.instabilityCount + 1,
            am1Quality = Am1QualityStatus.WARN
        )
    }

    fun onConnectionLost(state: CartTabletState): CartTabletState {
        val reloaded = cache?.loadAll() ?: state.cachedRecords
        return state.copy(
            am1Quality = Am1QualityStatus.OFFLINE,
            offlineFallbackActive = true,
            cachedRecords = reloaded
        )
    }
}

@Composable
fun CartTabletScreen(
    cacheFile: File? = null,
    modifier: Modifier = Modifier
) {
    val controller = remember(cacheFile) {
        CartTabletController(cache = cacheFile?.let { OfflineLogCache(it) })
    }
    var state by remember { mutableStateOf(controller.initialState()) }

    val statusDotColor = when (state.am1Quality) {
        Am1QualityStatus.GOOD -> Color(0xFF10B981)
        Am1QualityStatus.WARN -> Color(0xFFF59E0B)
        Am1QualityStatus.OFFLINE -> Color(0xFF64748B)
    }

    Surface(
        modifier = modifier.fillMaxSize(),
        color = MaterialTheme.colorScheme.background
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState())
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            // Constitutional Non-Clinical Research Banner
            Card(
                colors = CardDefaults.cardColors(containerColor = Color(0xFF1E293B)),
                modifier = Modifier
                    .fillMaxWidth()
                    .border(1.dp, Color(0xFF38BDF8), RoundedCornerShape(12.dp))
            ) {
                Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(
                        text = "NON-CLINICAL COMPUTATIONAL RESEARCH INSTRUMENTATION",
                        color = Color(0xFFE0F2FE),
                        style = MaterialTheme.typography.labelLarge,
                        fontWeight = FontWeight.Bold
                    )
                    Text(
                        text = "advisory_only=True | clinical_action_authorized=False | cure_claim=False | " +
                            "wet_lab_validation_required=True | sentience_claimed=False | " +
                            "zoe_clone_claimed=False | l5_agi_qualified=False",
                        color = Color(0xFFBAE6FD),
                        style = MaterialTheme.typography.bodySmall
                    )
                }
            }

            // Live AM-1 Quality Status Dot + Phase Header
            Card(modifier = Modifier.fillMaxWidth()) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(16.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween
                ) {
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(
                            text = "Phase: ${state.phase}",
                            style = MaterialTheme.typography.titleMedium,
                            fontWeight = FontWeight.Bold
                        )
                        Text(
                            text = "Sessions: ${state.sessionCount} | Blocks: ${state.blockCount} | Instability: ${state.instabilityCount}",
                            style = MaterialTheme.typography.bodyMedium
                        )
                        if (state.offlineFallbackActive) {
                            Text(
                                text = "Offline Cache Fallback Active (${state.cachedRecords.size} records)",
                                style = MaterialTheme.typography.bodySmall,
                                color = Color(0xFFF59E0B)
                            )
                        }
                    }

                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Box(
                            modifier = Modifier
                                .size(16.dp)
                                .clip(CircleShape)
                                .background(statusDotColor)
                        )
                        Spacer(modifier = Modifier.width(8.dp))
                        Text(
                            text = "AM-1: ${state.am1Quality.label}",
                            style = MaterialTheme.typography.titleSmall,
                            fontWeight = FontWeight.Bold
                        )
                    }
                }
            }

            // Glove-Friendly (>= 56.dp height) Control Buttons
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Button(
                    onClick = { state = controller.onStartSession(state) },
                    modifier = Modifier
                        .weight(1f)
                        .heightIn(min = 56.dp)
                        .height(64.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF047857))
                ) {
                    Text("Start Session", fontWeight = FontWeight.Bold)
                }

                Button(
                    onClick = { state = controller.onEndBlock(state) },
                    modifier = Modifier
                        .weight(1f)
                        .heightIn(min = 56.dp)
                        .height(64.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF1D4ED8))
                ) {
                    Text("End Block", fontWeight = FontWeight.Bold)
                }
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                Button(
                    onClick = { state = controller.onEndSession(state) },
                    modifier = Modifier
                        .weight(1f)
                        .heightIn(min = 56.dp)
                        .height(64.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF334155))
                ) {
                    Text("End Session", fontWeight = FontWeight.Bold)
                }

                Button(
                    onClick = { state = controller.onInstability(state) },
                    modifier = Modifier
                        .weight(1f)
                        .heightIn(min = 56.dp)
                        .height(64.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = Color(0xFFB45309))
                ) {
                    Text("Instability", fontWeight = FontWeight.Bold)
                }
            }

            // Live .P8 Telemetry Snapshot
            state.latestP8?.let { p8 ->
                Card(modifier = Modifier.fillMaxWidth()) {
                    Column(
                        modifier = Modifier.padding(16.dp),
                        verticalArrangement = Arrangement.spacedBy(6.dp)
                    ) {
                        Text(
                            text = "Kernel Snapshot (${p8.headerType}, N=${p8.n})",
                            style = MaterialTheme.typography.titleSmall,
                            fontWeight = FontWeight.Bold
                        )
                        Text(
                            text = "M=${AutonomyKernel.round2dp(p8.meanP)} | " +
                                "G(>179)=${AutonomyKernel.round2dp(p8.fractions[1])} | " +
                                "VG(>217)=${AutonomyKernel.round2dp(p8.fractions[2])} | " +
                                "K_uniform=${AutonomyKernel.round2dp(p8.kUniform)}",
                            fontFamily = FontFamily.Monospace,
                            style = MaterialTheme.typography.bodySmall
                        )
                        if (state.latestMicroLog.isNotEmpty()) {
                            Text(
                                text = state.latestMicroLog,
                                fontFamily = FontFamily.Monospace,
                                style = MaterialTheme.typography.bodySmall
                            )
                        }
                    }
                }
            }
        }
    }
}
