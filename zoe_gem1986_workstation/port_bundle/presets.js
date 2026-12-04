(function (root) {
  "use strict";

  const CONSTITUTION = Object.freeze({
    advisory_only: true,
    clinical_action_authorized: false,
    cure_claim: false,
    wet_lab_validation_required: true,
    sentience_claimed: false,
    zoe_clone_claimed: false,
    l5_agi_qualified: false
  });

  const CANONICAL_VECTOR_10_PRESET = Object.freeze({
    filename: "VECTOR10.P",
    patient: "vec10",
    session: "canonical_10",
    p_type: "knee_gait",
    phase: "early",
    vals: [0.2, 0.4, 0.5, 0.65, 0.7, 0.8, 0.9, 0.1, 0.6, 0.75],
    rawText: [
      "# Patient: vec10",
      "# Session: canonical_10",
      "# p_type: knee_gait",
      "# phase: early",
      "# N: 10",
      "0.2000",
      "0.4000",
      "0.5000",
      "0.6500",
      "0.7000",
      "0.8000",
      "0.9000",
      "0.1000",
      "0.6000",
      "0.7500"
    ].join("\n") + "\n"
  });

  const CARTRIDGE = {
    schema_id: "urn:zoe-swellmark:schemas:exo-autonomy-v1",
    schema_defs: [
      "AutonomyConstitution",
      "DeviceEntry",
      "AutonomyEvent",
      "EventGroupSummary",
      "SessionSummary",
      "PatientAutonomyProfile"
    ],
    constitution: CONSTITUTION,
    profile: {
      patient_id: "subj07",
      diagnosis_category: "post_stroke_hemiparesis",
      constitution: CONSTITUTION,
      devices: [
        { device_type: "knee_exo", device_model: "KneeExo_V5", side: "left" },
        { device_type: "ankle_exo", device_model: "AnkleExo_A2", side: "left" },
        { device_type: "arm_robot", device_model: "ArmRobot_R1", side: "right" }
      ],
      sessions: [
        {
          session_id: "week2_day1",
          date: "2026-11-24",
          rehab_phase: "early",
          summary: {
            patient_id: "subj07",
            session_id: "week2_day1",
            date: "2026-11-24",
            devices_used: ["KneeExo_V5", "AnkleExo_A2", "ArmRobot_R1"],
            rehab_phase: "early",
            constitution: CONSTITUTION,
            per_event_group: [
              {
                p_type: "knee_gait",
                n_events: 60,
                p_stats: { mean: 0.6205, median: 0.6363, p25: 0.6137, p75: 0.6611 },
                A_tau: { "0.50": 0.9667, "0.70": 0.0833, "0.85": 0.0 },
                K_phi: { uniform: 0.6205, early: 0.6625, late: 0.5631 }
              },
              {
                p_type: "ankle_gait",
                n_events: 50,
                p_stats: { mean: 0.7723, median: 0.7754, p25: 0.7368, p75: 0.8146 },
                A_tau: { "0.50": 1.0, "0.70": 0.94, "0.85": 0.02 },
                K_phi: { uniform: 0.7723, early: 0.7997, late: 0.7368 }
              },
              {
                p_type: "arm_reach",
                n_events: 30,
                p_stats: { mean: 0.7757, median: 0.779, p25: 0.756, p75: 0.794 },
                A_tau: { "0.50": 1.0, "0.70": 1.0, "0.85": 0.0 },
                K_phi: { uniform: 0.7756, early: 0.7891, late: 0.7583 }
              }
            ],
            triggered_rules: ["Q1"]
          }
        },
        {
          session_id: "week2_day3",
          date: "2026-11-27",
          rehab_phase: "early",
          summary: {
            patient_id: "subj07",
            session_id: "week2_day3",
            date: "2026-11-27",
            devices_used: ["KneeExo_V5", "AnkleExo_A2", "ArmRobot_R1"],
            rehab_phase: "early",
            constitution: CONSTITUTION,
            per_event_group: [
              {
                p_type: "knee_gait",
                n_events: 60,
                p_stats: { mean: 0.7587, median: 0.7503, p25: 0.7312, p75: 0.79 },
                A_tau: { "0.50": 1.0, "0.70": 0.9333, "0.85": 0.0167 },
                K_phi: { uniform: 0.7587, early: 0.7829, late: 0.728 }
              },
              {
                p_type: "ankle_gait",
                n_events: 50,
                p_stats: { mean: 0.8349, median: 0.8346, p25: 0.8177, p75: 0.8577 },
                A_tau: { "0.50": 1.0, "0.70": 1.0, "0.85": 0.32 },
                K_phi: { uniform: 0.8349, early: 0.8539, late: 0.8104 }
              },
              {
                p_type: "arm_reach",
                n_events: 30,
                p_stats: { mean: 0.825, median: 0.8263, p25: 0.8109, p75: 0.8398 },
                A_tau: { "0.50": 1.0, "0.70": 1.0, "0.85": 0.1333 },
                K_phi: { uniform: 0.825, early: 0.8374, late: 0.8088 }
              }
            ],
            triggered_rules: []
          }
        },
        {
          session_id: "week3_day2",
          date: "2026-12-03",
          rehab_phase: "early",
          summary: {
            patient_id: "subj07",
            session_id: "week3_day2",
            date: "2026-12-03",
            devices_used: ["KneeExo_V5", "AnkleExo_A2", "ArmRobot_R1"],
            rehab_phase: "early",
            constitution: CONSTITUTION,
            per_event_group: [
              {
                p_type: "knee_gait",
                n_events: 60,
                p_stats: { mean: 0.82, median: 0.8215, p25: 0.8035, p75: 0.8406 },
                A_tau: { "0.50": 1.0, "0.70": 1.0, "0.85": 0.1667 },
                K_phi: { uniform: 0.82, early: 0.8372, late: 0.7975 }
              },
              {
                p_type: "ankle_gait",
                n_events: 50,
                p_stats: { mean: 0.8332, median: 0.8377, p25: 0.8149, p75: 0.8533 },
                A_tau: { "0.50": 1.0, "0.70": 1.0, "0.85": 0.26 },
                K_phi: { uniform: 0.8332, early: 0.8523, late: 0.8086 }
              },
              {
                p_type: "arm_reach",
                n_events: 30,
                p_stats: { mean: 0.8244, median: 0.8281, p25: 0.8035, p75: 0.8398 },
                A_tau: { "0.50": 1.0, "0.70": 1.0, "0.85": 0.1 },
                K_phi: { uniform: 0.8244, early: 0.8364, late: 0.8088 }
              },
              {
                p_type: "task_walk_carry_place",
                n_events: 12,
                p_stats: { mean: 0.8715, median: 0.8955, p25: 0.8859, p75: 0.9007 },
                A_tau: { "0.50": 1.0, "0.70": 0.9167, "0.85": 0.9167 },
                K_phi: { uniform: 0.8715, early: 0.8979, late: 0.8339 }
              }
            ],
            triggered_rules: ["P2"]
          }
        },
        {
          session_id: "week4_day1",
          date: "2026-12-10",
          rehab_phase: "late",
          summary: {
            patient_id: "subj07",
            session_id: "week4_day1",
            date: "2026-12-10",
            devices_used: ["KneeExo_V5", "AnkleExo_A2", "ArmRobot_R1"],
            rehab_phase: "late",
            constitution: CONSTITUTION,
            per_event_group: [
              {
                p_type: "knee_gait",
                n_events: 60,
                p_stats: { mean: 0.8766, median: 0.8821, p25: 0.8545, p75: 0.9065 },
                A_tau: { "0.50": 1.0, "0.70": 1.0, "0.85": 0.7833 },
                K_phi: { uniform: 0.8766, early: 0.8965, late: 0.8507 }
              },
              {
                p_type: "ankle_gait",
                n_events: 50,
                p_stats: { mean: 0.8509, median: 0.8558, p25: 0.8339, p75: 0.8729 },
                A_tau: { "0.50": 1.0, "0.70": 1.0, "0.85": 0.56 },
                K_phi: { uniform: 0.8509, early: 0.8714, late: 0.8243 }
              },
              {
                p_type: "arm_reach",
                n_events: 30,
                p_stats: { mean: 0.8622, median: 0.87, p25: 0.8385, p75: 0.8902 },
                A_tau: { "0.50": 1.0, "0.70": 1.0, "0.85": 0.6333 },
                K_phi: { uniform: 0.8622, early: 0.8804, late: 0.8383 }
              },
              {
                p_type: "task_walk_carry_place",
                n_events: 12,
                p_stats: { mean: 0.9157, median: 0.9163, p25: 0.914, p75: 0.9187 },
                A_tau: { "0.50": 1.0, "0.70": 1.0, "0.85": 1.0 },
                K_phi: { uniform: 0.9157, early: 0.9182, late: 0.9125 }
              }
            ],
            triggered_rules: ["P1", "P3"]
          }
        }
      ]
    },
    p_files: {
      "S07W2D1A.P": "# Patient: subj07\n# Session: week2_day1\n# p_type: ankle_gait\n# phase: early\n# N: 50\n0.7546\n0.7193\n0.7905\n0.7077\n0.6443\n0.8020\n0.8064\n0.8119\n0.8377\n0.6698\n0.8368\n0.7756\n0.7477\n0.8155\n0.7580\n0.7292\n0.7752\n0.7744\n0.8160\n0.8363\n0.7617\n0.7380\n0.7343\n0.8432\n0.7501\n0.7701\n0.7207\n0.7420\n0.8038\n0.7644\n0.8335\n0.7844\n0.6838\n0.7787\n0.7278\n0.8222\n0.8260\n0.8198\n0.8342\n0.7816\n0.8671\n0.7364\n0.8273\n0.7855\n0.7788\n0.7181\n0.7218\n0.7783\n0.7411\n0.7313\n",
      "S07W2D1K.P": "# Patient: subj07\n# Session: week2_day1\n# p_type: knee_gait\n# phase: early\n# N: 60\n0.6917\n0.6449\n0.6373\n0.6213\n0.6319\n0.7166\n0.6285\n0.6332\n0.6877\n0.5905\n0.6060\n0.6186\n0.6140\n0.6477\n0.0000\n0.6994\n0.6113\n0.7187\n0.6565\n0.6059\n0.5929\n0.6412\n0.6658\n0.7233\n0.6363\n0.6417\n0.6448\n0.6781\n0.6187\n0.6763\n0.6275\n0.6983\n0.6126\n0.5947\n0.6341\n0.6185\n0.6203\n0.6363\n0.6113\n0.6016\n0.6413\n0.0000\n0.7197\n0.7227\n0.5290\n0.6587\n0.6595\n0.6447\n0.6509\n0.6327\n0.5665\n0.6473\n0.5673\n0.6916\n0.6183\n0.6432\n0.6997\n0.6358\n0.6730\n0.5908\n",
      "S07W2D1R.P": "# Patient: subj07\n# Session: week2_day1\n# p_type: arm_reach\n# phase: early\n# N: 30\n0.7561\n0.7584\n0.7496\n0.7326\n0.7721\n0.7938\n0.7413\n0.7559\n0.7925\n0.8045\n0.7506\n0.7428\n0.7801\n0.7940\n0.7456\n0.7600\n0.7612\n0.7713\n0.7877\n0.7880\n0.8139\n0.7943\n0.7503\n0.7859\n0.7842\n0.8140\n0.8004\n0.7778\n0.8074\n0.8032\n",
      "S07W2D3A.P": "# Patient: subj07\n# Session: week2_day3\n# p_type: ankle_gait\n# phase: early\n# N: 50\n0.8127\n0.8289\n0.8211\n0.8908\n0.8723\n0.8089\n0.8090\n0.8187\n0.8695\n0.8342\n0.8307\n0.8684\n0.8480\n0.7018\n0.8855\n0.7543\n0.8477\n0.8253\n0.8675\n0.8635\n0.8633\n0.8138\n0.8174\n0.8276\n0.8478\n0.8999\n0.8016\n0.8290\n0.7829\n0.8671\n0.8488\n0.8569\n0.8545\n0.8579\n0.8209\n0.8543\n0.8350\n0.7915\n0.8364\n0.8139\n0.8163\n0.8602\n0.8381\n0.8212\n0.9108\n0.8429\n0.8426\n0.7847\n0.8245\n0.8260\n",
      "S07W2D3K.P": "# Patient: subj07\n# Session: week2_day3\n# p_type: knee_gait\n# phase: early\n# N: 60\n0.8074\n0.7088\n0.8051\n0.6970\n0.7179\n0.7913\n0.8775\n0.8243\n0.7297\n0.8096\n0.7495\n0.7467\n0.7595\n0.7571\n0.7440\n0.7979\n0.7491\n0.6851\n0.6539\n0.7604\n0.7309\n0.7124\n0.7803\n0.7375\n0.7956\n0.7498\n0.8301\n0.7501\n0.7545\n0.7437\n0.7348\n0.7795\n0.7313\n0.7104\n0.7698\n0.8131\n0.7249\n0.8341\n0.8190\n0.7896\n0.7498\n0.7086\n0.7423\n0.7166\n0.7964\n0.7352\n0.8335\n0.7781\n0.7161\n0.7553\n0.7821\n0.7505\n0.7892\n0.7606\n0.7783\n0.6602\n0.7460\n0.7401\n0.7945\n0.7269\n",
      "S07W2D3R.P": "# Patient: subj07\n# Session: week2_day3\n# p_type: arm_reach\n# phase: early\n# N: 30\n0.7852\n0.8120\n0.8335\n0.7810\n0.8467\n0.8484\n0.8271\n0.8089\n0.8255\n0.8451\n0.8243\n0.8360\n0.8378\n0.8405\n0.8521\n0.8105\n0.8077\n0.8224\n0.8599\n0.7800\n0.8342\n0.8226\n0.8311\n0.8200\n0.8529\n0.8228\n0.8088\n0.8292\n0.8609\n0.7824\n",
      "S07W3D2A.P": "# Patient: subj07\n# Session: week3_day2\n# p_type: ankle_gait\n# phase: early\n# N: 50\n0.8452\n0.8448\n0.8117\n0.8287\n0.8263\n0.8546\n0.8206\n0.8489\n0.8407\n0.8645\n0.7820\n0.8291\n0.9242\n0.7422\n0.7820\n0.8490\n0.8459\n0.7860\n0.8382\n0.8398\n0.8374\n0.8494\n0.8560\n0.8373\n0.7935\n0.7881\n0.8167\n0.8469\n0.8177\n0.7653\n0.7965\n0.8579\n0.8429\n0.8364\n0.8674\n0.8599\n0.8758\n0.9065\n0.8339\n0.8602\n0.9039\n0.8381\n0.7992\n0.8165\n0.7781\n0.8084\n0.8575\n0.8144\n0.8350\n0.8603\n",
      "S07W3D2K.P": "# Patient: subj07\n# Session: week3_day2\n# p_type: knee_gait\n# phase: early\n# N: 60\n0.8627\n0.8461\n0.7456\n0.8341\n0.8664\n0.8640\n0.7860\n0.8118\n0.8567\n0.8093\n0.8548\n0.8292\n0.8043\n0.8477\n0.7863\n0.8041\n0.8609\n0.8204\n0.8169\n0.8355\n0.8013\n0.7522\n0.8010\n0.7590\n0.8335\n0.8190\n0.8002\n0.8221\n0.8402\n0.7520\n0.8419\n0.8268\n0.8497\n0.8127\n0.8402\n0.8211\n0.7656\n0.8761\n0.7819\n0.8562\n0.8271\n0.8418\n0.7722\n0.8295\n0.8359\n0.8241\n0.8181\n0.8350\n0.8635\n0.8139\n0.8302\n0.8215\n0.8576\n0.8215\n0.7974\n0.8214\n0.7615\n0.8148\n0.8149\n0.8018\n",
      "S07W3D2R.P": "# Patient: subj07\n# Session: week3_day2\n# p_type: arm_reach\n# phase: early\n# N: 30\n0.8371\n0.8225\n0.7966\n0.8150\n0.8499\n0.8328\n0.8048\n0.8302\n0.7888\n0.8009\n0.8148\n0.8266\n0.8031\n0.8246\n0.8313\n0.8363\n0.8608\n0.7940\n0.8443\n0.8658\n0.8144\n0.8391\n0.7876\n0.8014\n0.8030\n0.8426\n0.8420\n0.8507\n0.8297\n0.8400\n",
      "S07W3D2T.P": "# Patient: subj07\n# Session: week3_day2\n# p_type: task_walk_carry_place\n# phase: early\n# N: 12\n0.8960\n0.9012\n0.9006\n0.6268\n0.9067\n0.8882\n0.8789\n0.8928\n0.8970\n0.8949\n0.8605\n0.9139\n",
      "S07W4D1A.P": "# Patient: subj07\n# Session: week4_day1\n# p_type: ankle_gait\n# phase: late\n# N: 50\n0.8075\n0.8429\n0.8608\n0.8388\n0.8772\n0.8599\n0.7946\n0.8614\n0.9307\n0.7735\n0.9065\n0.8738\n0.8168\n0.9050\n0.8809\n0.8748\n0.8560\n0.8416\n0.8639\n0.7764\n0.8737\n0.8695\n0.8493\n0.8465\n0.8344\n0.8432\n0.7734\n0.8228\n0.8557\n0.8429\n0.8515\n0.8590\n0.8585\n0.7897\n0.9068\n0.7893\n0.8146\n0.9040\n0.8337\n0.8609\n0.8683\n0.8706\n0.9033\n0.8649\n0.8122\n0.9018\n0.8209\n0.8502\n0.8421\n0.8885\n",
      "S07W4D1K.P": "# Patient: subj07\n# Session: week4_day1\n# p_type: knee_gait\n# phase: late\n# N: 60\n0.8708\n0.8923\n0.8467\n0.8369\n0.9071\n0.8504\n0.9337\n0.8273\n0.8752\n0.8826\n0.9072\n0.8553\n0.9021\n0.8693\n0.8437\n0.9154\n0.8526\n0.9085\n0.8821\n0.8558\n0.8935\n0.8803\n0.9087\n0.8569\n0.8433\n0.8864\n0.8867\n0.8485\n0.8833\n0.8023\n0.8800\n0.8134\n0.8831\n0.9078\n0.7783\n0.9340\n0.9513\n0.8969\n0.8822\n0.8658\n0.8565\n0.8818\n0.8843\n0.9087\n0.8494\n0.9063\n0.8338\n0.8672\n0.9289\n0.8358\n0.7844\n0.8551\n0.9156\n0.8573\n0.8909\n0.9056\n0.9113\n0.9133\n0.9159\n0.8979\n",
      "S07W4D1R.P": "# Patient: subj07\n# Session: week4_day1\n# p_type: arm_reach\n# phase: late\n# N: 30\n0.8482\n0.8270\n0.8301\n0.8679\n0.8744\n0.8534\n0.8367\n0.8851\n0.9025\n0.8722\n0.8966\n0.8456\n0.8502\n0.8897\n0.8904\n0.9054\n0.8173\n0.8057\n0.7950\n0.8438\n0.8921\n0.8745\n0.8925\n0.8891\n0.9005\n0.8987\n0.8640\n0.8838\n0.8303\n0.8047\n",
      "S07W4D1T.P": "# Patient: subj07\n# Session: week4_day1\n# p_type: task_walk_carry_place\n# phase: late\n# N: 12\n0.9055\n0.9148\n0.9102\n0.9132\n0.9142\n0.9166\n0.9191\n0.9159\n0.9167\n0.9187\n0.9251\n0.9187\n"
    },
    sample_events: {
      ankle_gait: {
        event_id: "subj07_week3_day2_ankle_0001",
        patient_id: "subj07",
        session_id: "week3_day2",
        timestamp_start: "2026-12-03T09:30:10.000Z",
        timestamp_end: "2026-12-03T09:30:10.850Z",
        environment: "research-lab",
        device_context: {
          devices: [
            {
              device_type: "ankle_exo",
              device_model: "AnkleExo_A2",
              side: "left",
              assist_mode: "dorsi_push_v2",
              firmware_version: "2.1.0"
            }
          ]
        },
        task_context: {
          task_type: "gait_cycle",
          task_name: "level_walk_clearance",
          rehab_phase: "early"
        },
        signals_summary: {
          mtc_cm: 2.693,
          step_len_paretic_m: 0.54,
          step_len_nonparetic_m: 0.589,
          peak_ankle_moment_norm: 0.997,
          user_effort_proxy: 0.477,
          dorsi_phase_error: 0.066,
          planta_phase_error: 0.04
        },
        patient_ratings: { comfort: 0.8, pain: 0.1, fatigue: 0.3 },
        safety_flags: { instability: false, aborted: false },
        scores: {
          p_raw: 0.8452,
          p_type: "ankle_gait",
          components: {
            clearance_score: 1.0,
            symmetry_score: 0.6479,
            load_safety: 1.0,
            effort_score: 0.8976,
            timing_score: 0.5886,
            comfort_pain: 0.85
          },
          p_version: "exo_autonomy_ankle_v1"
        }
      },
      arm_reach: {
        event_id: "subj07_week3_day2_arm_0001",
        patient_id: "subj07",
        session_id: "week3_day2",
        timestamp_start: "2026-12-03T10:05:10.000Z",
        timestamp_end: "2026-12-03T10:05:12.400Z",
        environment: "research-lab",
        device_context: {
          devices: [
            {
              device_type: "arm_robot",
              device_model: "ArmRobot_R1",
              side: "right",
              assist_mode: "assist_as_needed",
              firmware_version: "3.0.0"
            }
          ]
        },
        task_context: {
          task_type: "reach",
          task_name: "forward_reach",
          rehab_phase: "early",
          target_description: "Reach forward to target at shoulder height"
        },
        signals_summary: {
          task_success: true,
          movement_duration_s: 2.13,
          endpoint_error_cm: 1.66,
          movement_smoothness: 0.823,
          user_force_share: 0.531,
          compensation_score: 0.134,
          max_assist_torque_norm: 0.454
        },
        patient_ratings: { comfort: 0.82, pain: 0.08, fatigue: 0.35 },
        safety_flags: { instability: false, aborted: false },
        scores: {
          p_raw: 0.8371,
          p_type: "arm_reach",
          components: {
            task_score: 0.718,
            smoothness_score: 0.823,
            effort_balance_score: 0.8686,
            compensation_control: 0.866,
            load_safety: 1.0,
            comfort_pain: 0.87
          },
          p_version: "exo_autonomy_arm_v1"
        }
      },
      knee_gait: {
        event_id: "subj07_week3_day2_knee_0001",
        patient_id: "subj07",
        session_id: "week3_day2",
        timestamp_start: "2026-12-03T09:15:20.000Z",
        timestamp_end: "2026-12-03T09:15:20.850Z",
        environment: "research-lab",
        device_context: {
          devices: [
            {
              device_type: "knee_exo",
              device_model: "KneeExo_V5",
              side: "left",
              assist_mode: "adaptive_v5",
              firmware_version: "1.2.3"
            }
          ]
        },
        task_context: {
          task_type: "gait_cycle",
          task_name: "level_walk",
          rehab_phase: "early",
          target_speed_m_s: 0.6
        },
        signals_summary: {
          speed_m_s: 0.643,
          target_speed_m_s: 0.6,
          step_len_paretic_m: 0.54,
          step_len_nonparetic_m: 0.563,
          peak_knee_moment_norm: 0.953,
          user_effort_proxy: 0.507,
          phase_error: 0.01
        },
        patient_ratings: { comfort: 0.84, pain: 0.08, fatigue: 0.3 },
        safety_flags: { instability: false, aborted: false },
        scores: {
          p_raw: 0.8627,
          p_type: "knee_gait",
          components: {
            perf_score: 0.7508,
            symmetry_score: 0.8118,
            load_safety: 0.9881,
            effort_score: 0.7961,
            assist_timing_score: 0.9048,
            comfort_pain: 0.88
          },
          p_version: "exo_autonomy_knee_v1"
        }
      },
      task_walk_carry_place: {
        event_id: "subj07_week3_day2_task_0001",
        patient_id: "subj07",
        session_id: "week3_day2",
        timestamp_start: "2026-12-03T10:35:00.000Z",
        timestamp_end: "2026-12-03T10:35:14.200Z",
        environment: "research-lab",
        device_context: {
          devices: [
            { device_type: "knee_exo", device_model: "KneeExo_V5", side: "left", assist_mode: "adaptive_v5" },
            { device_type: "ankle_exo", device_model: "AnkleExo_A2", side: "left", assist_mode: "dorsi_push_v2" },
            { device_type: "arm_robot", device_model: "ArmRobot_R1", side: "right", assist_mode: "assist_as_needed" }
          ]
        },
        task_context: {
          task_type: "functional_task",
          task_name: "walk_carry_place",
          rehab_phase: "early",
          target_description: "Walk 6m carrying cup and place on counter target"
        },
        signals_summary: {
          knee_p_mean: 0.831,
          ankle_p_mean: 0.81,
          arm_p_mean: 0.797,
          task_success: true,
          task_duration_s: 13.41
        },
        patient_ratings: { comfort: 0.84, pain: 0.07, fatigue: 0.36 },
        safety_flags: { instability: false, aborted: false },
        scores: {
          p_raw: 0.896,
          p_type: "task_walk_carry_place",
          components: {
            limb_coord: 0.8072,
            task_completion: 1.0,
            pacing: 1.0,
            comfort_pain: 0.885
          },
          p_version: "exo_autonomy_task_v1"
        }
      }
    }
  };

  const AUTONOMY_SCHEMA_SUMMARY = {
    $id: "urn:zoe-swellmark:schemas:exo-autonomy-v1",
    title: "Zoe Swellmark Computational Biomechanics Autonomy Schema Suite (v1)",
    constitution: CONSTITUTION,
    defs: [
      "AutonomyConstitution",
      "DeviceEntry",
      "AutonomyEvent",
      "EventGroupSummary",
      "SessionSummary",
      "PatientAutonomyProfile"
    ],
    strict_A_tau: "A_tau(p) = |{x in X : p(x) > tau}| / |X|",
    k_uniform_21pt: "0.05 * sum_{k=0}^{19} A_{0.05*k}(p)",
    p8_quantization: "Math.round(clamp01(v) * 255)"
  };

  const GEM_C_ARCH_NOTES = [
    "/* Zoe Swellmark GEM (1986) Autonomy Workstation - C99 VDI/AES Architecture",
    " * Advisory only. Not a cleared medical device.",
    " * Reference: Phillip Balma & William Fitler, Programmer's Guide to GEM (SYBEX, 1986)",
    " *",
    " * 1. Workstation Lifecycle (Ch. 3 pp. 142-161):",
    " *    gl_apid = appl_init();",
    " *    graf_handle(&gl_wchar, &gl_hchar, &gl_wbox, &gl_hbox);",
    " *    for (i = 0; i < 10; i++) work_in[i] = 1;",
    " *    work_in[10] = 2; /* Raster Coordinates (RC) required by AES Window Manager */",
    " *    v_opnvwk(work_in, &vdi_handle, work_out);",
    " *",
    " * 2. Dirty-Rectangle Window Redrawing (Ch. 4 pp. 261-266):",
    " *    wind_update(BEG_UPDATE);",
    " *    graf_mouse(M_OFF, 0L);",
    " *    wind_get(wh, WF_FIRSTXYWH, &box.g_x, &box.g_y, &box.g_w, &box.g_h);",
    " *    while (box.g_w > 0 && box.g_h > 0) {",
    " *        if (rc_intersect(&dirty, &box)) {",
    " *            vs_clip(vdi_handle, TRUE, clip_pxy);",
    " *            draw_autonomy_workarea(&work);",
    " *            vs_clip(vdi_handle, FALSE, clip_pxy);",
    " *        }",
    " *        wind_get(wh, WF_NEXTXYWH, &box.g_x, &box.g_y, &box.g_w, &box.g_h);",
    " *    }",
    " *    graf_mouse(M_ON, 0L);",
    " *    wind_update(END_UPDATE);",
    " *",
    " * 3. Monochrome-Portable VDI Charts (Ch. 3 pp. 200-206):",
    " *    Uses vsf_interior(vdi_handle, FIS_PATTERN / FIS_HATCH) + vsf_style()",
    " *    with v_bar() and dotted/solid v_pline() so 1-bit 640x400 displays",
    " *    (Atari ST SM124 / Hercules / EGA monochrome) preserve visual separation.",
    " *",
    " * 4. Calibration & Strict Threshold Parity Verified in autonomy_core.c:",
    " *    - Early-phase knee weights normalized (sum = 1.00).",
    " *    - Strict A_tau(p) uses p(x) > tau across C99, Python, and JS.",
    " *    - Canonical 10-Value Vector yields meanP = 0.56, K_uniform_21pt = 0.56.",
    " */"
  ].join("\n");

  const GEMPresets = {
    CONSTITUTION: CONSTITUTION,
    CANONICAL_VECTOR_10_PRESET: CANONICAL_VECTOR_10_PRESET,
    CARTRIDGE: CARTRIDGE,
    AUTONOMY_SCHEMA_SUMMARY: AUTONOMY_SCHEMA_SUMMARY,
    GEM_C_ARCH_NOTES: GEM_C_ARCH_NOTES
  };

  root.GEMPresets = GEMPresets;
  if (typeof module !== "undefined" && module.exports) {
    module.exports = GEMPresets;
  }
})(typeof globalThis !== "undefined" ? globalThis : this);
