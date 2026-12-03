export interface ClinicalPreset {
  id: 'bococizumab' | 'adalimumab' | 'trastuzumab';
  name: string;
  clinicalMeta: string;
  isotypeShort: string;
  hcSubtype: 'IgG1' | 'IgG2' | 'IgG4';
  lcSubtype: 'Kappa' | 'Lambda';
  riskTag: 'High risk' | 'Balanced' | 'Low risk';
  riskTone: 'high' | 'balanced' | 'low';
  vh: string;
  vl: string;
  precomputed3d: {
    dipoleAxial74: number;
    zsAcsins74_3d: number;
    zsHic3d: number;
    zsPr3d: number;
    sasaAromCdr3d: number;
  };
  clinicalAssays: {
    acsinsPh74: number;
    hic: number;
    prCho: number;
    tm2: number;
    titer: number;
  };
}

export const CLINICAL_PRESETS: ReadonlyArray<ClinicalPreset> = [
  {
    id: 'bococizumab',
    name: 'Bococizumab',
    clinicalMeta: 'AC-SINS 20.1 nm · IgG2 κ',
    isotypeShort: 'IgG2 κ',
    hcSubtype: 'IgG2',
    lcSubtype: 'Kappa',
    riskTag: 'High risk',
    riskTone: 'high',
    vh: 'QVQLVQSGAEVKKPGASVKVSCKASGYTFTSYYMHWVRQAPGQGLEWMGEISPFGGRTNYNEKFKSRVTMTRDTSTSTVYMELSSLRSEDTAVYYCARERPLYASDLWGQGTTVTVSS',
    vl: 'DIQMTQSPSSLSASVGDRVTITCRASQGISSALAWYQQKPGKAPKLLIYSASYRYTGVPSRFSGSGSGTDFTFTISSLQPEDIATYYCQQRYSLWRTFGQGTKLEIK',
    precomputed3d: {
      dipoleAxial74: 0.532,
      zsAcsins74_3d: 8.995,
      zsHic3d: -1.565,
      zsPr3d: 4.692,
      sasaAromCdr3d: 748.974,
    },
    clinicalAssays: {
      acsinsPh74: 20.125,
      hic: 2.76,
      prCho: 0.463,
      tm2: 77.46,
      titer: 167.77,
    },
  },
  {
    id: 'adalimumab',
    name: 'Adalimumab',
    clinicalMeta: 'AC-SINS 7.5 nm · IgG1 κ',
    isotypeShort: 'IgG1 κ',
    hcSubtype: 'IgG1',
    lcSubtype: 'Kappa',
    riskTag: 'Balanced',
    riskTone: 'balanced',
    vh: 'EVQLVESGGGLVQPGRSLRLSCAASGFTFDDYAMHWVRQAPGKGLEWVSAITWNSGHIDYADSVEGRFTISRDNAKNSLYLQMNSLRAEDTAVYYCAKVSYLSTASSLDYWGQGTLVTVSS',
    vl: 'DIQMTQSPSSLSASVGDRVTITCRASQGIRNYLAWYQQKPGKAPKLLIYAASTLQSGVPSRFSGSGSGTDFTLTISSLQPEDVATYYCQRYNRAPYTFGQGTKVEIK',
    precomputed3d: {
      dipoleAxial74: -35.372,
      zsAcsins74_3d: 5.377,
      zsHic3d: -1.025,
      zsPr3d: 2.116,
      sasaAromCdr3d: 571.848,
    },
    clinicalAssays: {
      acsinsPh74: 7.5,
      hic: 2.495,
      prCho: 0.183,
      tm2: 84.84,
      titer: 313.39,
    },
  },
  {
    id: 'trastuzumab',
    name: 'Trastuzumab',
    clinicalMeta: 'AC-SINS 1.0 nm · IgG1 κ',
    isotypeShort: 'IgG1 κ',
    hcSubtype: 'IgG1',
    lcSubtype: 'Kappa',
    riskTag: 'Low risk',
    riskTone: 'low',
    vh: 'EVQLVESGGGLVQPGGSLRLSCAASGFNIKDTYIHWVRQAPGKGLEWVARIYPTNGYTRYADSVKGRFTISADTSKNTAYLQMNSLRAEDTAVYYCSRWGGDGFYAMDYWGQGTLVTVSS',
    vl: 'DIQMTQSPSSLSASVGDRVTITCRASQDVNTAVAWYQQKPGKAPKLLIYSASFLYSGVPSRFSGSRSGTDFTLTISSLQPEDFATYYCQQHYTTPPTFGQGTKVEIK',
    precomputed3d: {
      dipoleAxial74: -16.825,
      zsAcsins74_3d: 9.151,
      zsHic3d: -0.548,
      zsPr3d: 2.143,
      sasaAromCdr3d: 873.397,
    },
    clinicalAssays: {
      acsinsPh74: 1.0,
      hic: 2.675,
      prCho: 0.0,
      tm2: 82.745,
      titer: 352.37,
    },
  },
];

// Exact sorted 246-antibody GDPa1 empirical distributions for live clinical percentile ranking
export const GDPA1_REF_ZS_ACSINS_74_SEQ: readonly number[] = [
  11.0378, 15.6393, 15.7584, 16.3237, 16.8187, 16.9268, 17.7503, 17.9226, 18.1451, 18.2792, 18.2935, 18.3531, 18.3721,
  18.3731, 18.4388, 18.463, 18.6558, 18.8055, 19.1814, 19.667, 19.7286, 19.8298, 19.8443, 20.0174, 20.0525, 20.0562,
  20.1398, 20.5966, 20.6415, 20.8761, 20.9797, 21.1523, 21.1797, 21.4725, 21.7885, 21.8038, 22.0946, 22.1621, 22.3268,
  22.3399, 22.3673, 22.4352, 22.5943, 22.7119, 22.7659, 22.7818, 22.8086, 22.9318, 22.939, 22.9529, 23.0861, 23.19,
  23.2035, 23.2534, 23.3172, 23.4313, 23.4708, 23.4935, 23.578, 23.5873, 23.7665, 23.7805, 23.8416, 23.874, 23.9548,
  24.0614, 24.1505, 24.178, 24.2054, 24.2108, 24.2295, 24.2762, 24.2804, 24.492, 24.5119, 24.5299, 24.5669, 24.6683,
  24.8119, 24.8778, 24.8988, 24.9044, 25.0115, 25.0228, 25.0243, 25.0632, 25.0902, 25.1253, 25.2461, 25.2666, 25.2693,
  25.3855, 25.3899, 25.3996, 25.4334, 25.45, 25.5064, 25.5227, 25.5355, 25.5521, 25.5956, 25.5997, 25.6114, 25.655,
  25.7953, 25.8274, 25.8808, 25.9048, 25.9087, 25.96, 26.0401, 26.0495, 26.1319, 26.1559, 26.2034, 26.2354, 26.3368,
  26.3578, 26.4866, 26.5878, 26.605, 26.6297, 26.6758, 26.6874, 26.6919, 26.7163, 26.7384, 26.7626, 26.8697, 26.8753,
  26.9173, 26.9257, 26.976, 26.976, 27.0171, 27.0455, 27.0855, 27.1248, 27.1753, 27.1773, 27.2007, 27.2801, 27.3751,
  27.4346, 27.5103, 27.5344, 27.5641, 27.5809, 27.5906, 27.6495, 27.7367, 27.7948, 27.9845, 28.0004, 28.0193, 28.0509,
  28.2602, 28.2807, 28.4019, 28.4027, 28.4326, 28.5088, 28.575, 28.5777, 28.6276, 28.6758, 28.7249, 28.804, 28.9631,
  29.0236, 29.0327, 29.1788, 29.193, 29.355, 29.3872, 29.4202, 29.4698, 29.5368, 29.5416, 29.5558, 29.6994, 29.811,
  29.887, 29.9257, 29.9655, 29.9882, 29.9921, 30.1029, 30.117, 30.1355, 30.1916, 30.379, 30.3869, 30.4964, 30.5828,
  30.6311, 30.6403, 30.7519, 30.984, 31.0871, 31.094, 31.2253, 31.4182, 31.4183, 31.457, 31.4647, 31.6407, 31.8002,
  31.8236, 31.9109, 31.9165, 32.0394, 32.2166, 32.325, 32.3732, 32.5772, 32.6105, 32.6414, 32.7169, 32.7643, 32.7708,
  32.7953, 32.8675, 33.0279, 33.0775, 33.1629, 33.3348, 33.6218, 33.7164, 33.8651, 34.2131, 34.2751, 34.5809, 34.6364,
  34.6843, 34.8736, 35.235, 35.3509, 35.3725, 36.6397, 36.8489, 37.6726, 37.7675, 37.8663, 39.432, 44.4259,
];

export const GDPA1_REF_ZS_HIC_SEQ: readonly number[] = [
  34.3687, 35.3829, 35.8242, 36.9348, 37.5669, 37.8846, 38.1011, 38.3216, 38.6993, 38.7059, 38.96, 39.5097, 39.5226,
  39.6466, 39.7724, 40.1144, 40.2169, 40.2789, 40.9679, 41.1506, 41.3436, 41.6554, 41.8769, 41.9801, 42.0151, 42.0873,
  42.3514, 42.6181, 42.8108, 42.8314, 42.8572, 42.9165, 43.0891, 43.2134, 43.6106, 43.6688, 43.7003, 43.9677, 43.9696,
  43.9778, 44.0389, 44.1339, 44.3104, 44.3344, 44.447, 44.6236, 44.8389, 44.8993, 44.9995, 44.9995, 45.0791, 45.0832,
  45.0921, 45.2984, 45.4574, 45.5165, 45.528, 45.603, 45.6634, 45.668, 45.9183, 45.9559, 46.2866, 46.306, 46.4216,
  46.4408, 46.5543, 46.5635, 46.6491, 46.7216, 46.8622, 47.1688, 47.5142, 47.5311, 47.582, 47.5882, 47.6725, 47.6938,
  47.897, 47.9268, 48.0026, 48.0165, 48.1059, 48.1657, 48.2376, 48.2924, 48.3035, 48.3138, 48.3138, 48.3636, 48.3989,
  48.4608, 48.5142, 48.7517, 48.76, 48.8657, 48.8886, 49.2075, 49.3492, 49.3524, 49.3697, 49.4462, 49.4514, 49.5515,
  49.6311, 49.6744, 49.7049, 49.9483, 49.9535, 49.9881, 50.0241, 50.1216, 50.2261, 50.2305, 50.2847, 50.4442, 50.4597,
  50.4648, 50.5266, 50.5542, 50.5946, 50.6153, 50.6282, 50.6995, 50.8027, 50.9173, 50.9929, 51.022, 51.2305, 51.3394,
  51.4047, 51.446, 51.5746, 51.6938, 51.7229, 52.0124, 52.1232, 52.2427, 52.4578, 52.4672, 52.5119, 52.5423, 52.6818,
  52.764, 52.8791, 52.8866, 52.907, 52.9249, 52.9504, 52.9748, 53.1591, 53.2797, 53.3137, 53.3661, 53.4912, 53.6556,
  53.7965, 54.05, 54.0913, 54.4523, 54.5306, 54.5974, 54.7017, 54.8505, 54.9276, 55.0297, 55.0456, 55.1274, 55.2171,
  55.2316, 55.2937, 55.3155, 55.4066, 55.4438, 55.463, 55.4642, 55.5634, 55.7511, 55.8147, 55.8602, 55.8948, 55.9456,
  56.1129, 56.3214, 56.4484, 56.4654, 56.517, 56.5965, 56.8618, 56.8924, 57.3474, 57.4855, 57.5995, 57.6486, 57.8732,
  57.9016, 58.0311, 58.0993, 58.1201, 58.2321, 58.2917, 58.3564, 58.4887, 58.5276, 58.606, 58.7314, 58.8262, 58.8738,
  58.9969, 59.3791, 59.6738, 59.7499, 59.8871, 59.9236, 60.041, 60.0775, 60.2273, 60.2728, 60.4061, 60.6241, 60.6971,
  60.7289, 61.0629, 61.2464, 61.8211, 61.9586, 62.121, 62.3307, 62.4017, 63.0916, 63.263, 63.3595, 63.3895, 63.4234,
  64.322, 64.7766, 65.5251, 65.734, 66.2094, 67.135, 67.3338, 67.9086, 68.3317, 68.4596, 69.6549, 70.2485,
];

export const GDPA1_REF_ZS_PR_SEQ: readonly number[] = [
  9.838, 13.1689, 14.9496, 15.4169, 16.6996, 17.1269, 17.2117, 17.2496, 17.2523, 17.7099, 18.135, 18.6431, 18.6676,
  18.8492, 19.3989, 19.4612, 19.7613, 20.297, 20.3009, 20.317, 20.3978, 20.4054, 20.5689, 20.5867, 20.5935, 20.7348,
  20.7756, 21.2143, 21.4063, 21.698, 21.7539, 21.849, 21.9608, 22.1011, 22.1408, 22.2037, 22.2543, 22.7525, 23.0289,
  23.1675, 23.4045, 23.5453, 23.7337, 23.8445, 23.9421, 24.0479, 24.0617, 24.0836, 24.1245, 24.2104, 24.32, 24.3914,
  24.5733, 24.598, 24.8328, 24.9003, 24.9517, 24.9829, 25.0227, 25.0417, 25.078, 25.1143, 25.117, 25.1482, 25.1602,
  25.3422, 25.4292, 25.4648, 25.5515, 25.6044, 25.6964, 25.7616, 25.8472, 25.8824, 25.9219, 26.0313, 26.0785, 26.0875,
  26.0883, 26.1982, 26.6181, 26.6234, 26.6318, 26.6513, 26.6983, 26.7615, 26.7838, 26.8011, 26.8393, 26.8629, 26.9401,
  26.9608, 26.9722, 27.0865, 27.1174, 27.2264, 27.3235, 27.3292, 27.4077, 27.4164, 27.6538, 27.656, 27.805, 28.0572,
  28.1952, 28.3655, 28.3993, 28.4204, 28.6573, 28.6997, 28.7283, 28.8877, 28.9428, 28.9756, 29.031, 29.1025, 29.1058,
  29.1649, 29.1681, 29.2599, 29.2671, 29.4551, 29.6874, 29.7533, 29.7869, 29.802, 29.9923, 30.0317, 30.1422, 30.1945,
  30.4671, 30.5154, 30.5622, 30.5934, 30.6538, 30.691, 30.8748, 30.932, 30.9547, 31.001, 31.0828, 31.1378, 31.2077,
  31.2692, 31.3506, 31.4897, 31.5528, 31.5679, 31.6017, 31.6583, 31.6651, 31.7817, 31.7817, 31.9993, 32.0233, 32.0687,
  32.2124, 32.2536, 32.3338, 32.3565, 32.3656, 32.4227, 32.5456, 32.6812, 32.845, 32.8643, 32.8673, 32.974, 33.1203,
  33.1608, 33.1639, 33.1674, 33.6074, 33.6292, 33.7034, 33.9351, 34.008, 34.1912, 34.2103, 34.2617, 34.2933, 34.3764,
  34.5082, 34.7465, 34.8556, 34.8934, 34.9964, 35.0412, 35.1587, 35.2342, 35.2614, 35.5048, 35.5137, 35.5272, 35.7344,
  35.7799, 35.8179, 36.0454, 36.1654, 36.2182, 36.4648, 36.4835, 36.5002, 36.6461, 36.6719, 36.8174, 37.0066, 37.0546,
  37.1295, 37.2226, 37.3275, 37.8371, 37.8856, 37.9807, 38.0083, 38.0871, 38.2781, 38.4702, 38.5002, 38.5406, 38.6454,
  38.7778, 38.8304, 38.9418, 39.7967, 40.3868, 40.564, 40.6179, 40.9854, 41.311, 41.3172, 41.3813, 41.6934, 41.7124,
  42.0279, 42.3243, 43.9533, 44.2198, 44.6877, 45.194, 45.4406, 46.0855, 47.75, 49.0104, 49.1795, 51.0731,
];

export function empiricalPercentile(value: number, sortedRef: readonly number[]): number {
  const n = sortedRef.length;
  if (n === 0) return 50;
  let less = 0;
  let eq = 0;
  for (let i = 0; i < n; i++) {
    const x = sortedRef[i];
    if (x < value - 1e-4) {
      less++;
    } else if (Math.abs(x - value) <= 1e-4) {
      eq++;
    } else {
      break;
    }
  }
  const pct = Math.round((100.0 * (less + 0.5 * eq)) / n);
  return Math.max(1, Math.min(99, pct));
}

export function ordinalSuffix(n: number): string {
  const mod100 = n % 100;
  if (mod100 >= 11 && mod100 <= 13) return `${n}th`;
  switch (n % 10) {
    case 1:
      return `${n}st`;
    case 2:
      return `${n}nd`;
    case 3:
      return `${n}rd`;
    default:
      return `${n}th`;
  }
}

export function riskLevelFromPct(pct: number): { label: 'High' | 'Moderate' | 'Low'; tone: 'high' | 'moderate' | 'low' } {
  if (pct >= 75) return { label: 'High', tone: 'high' };
  if (pct >= 45) return { label: 'Moderate', tone: 'moderate' };
  return { label: 'Low', tone: 'low' };
}

export const SAMPLE_AI_CSV = [
  'antibody,ablang2,esm2,isotype',
  'bococizumab,0.82,0.74,IgG2',
  'adalimumab,0.31,0.29,IgG1',
  'trastuzumab,0.18,0.22,IgG1',
].join('\n');

export interface ZeroShotBarRow {
  label: string;
  mobileLabel: string;
  value: number;
  display: string;
  color: string;
  bold?: boolean;
  valColor: string;
  hideOnMobile?: boolean;
}

export const BENCHMARK_CARD_A_ROWS: ReadonlyArray<ZeroShotBarRow> = [
  {
    label: 'ThermoAb zero-shot physics',
    mobileLabel: 'ThermoAb zero-shot physics',
    value: 0.5518,
    display: '+0.55',
    color: '#C84B31',
    bold: true,
    valColor: '#A63923',
  },
  {
    label: 'Best official AI (AbLang2, trained)',
    mobileLabel: 'Best official AI (AbLang2)',
    value: 0.5344,
    display: '+0.53',
    color: '#2457C5',
    valColor: '#47505E',
  },
  {
    label: 'Raw 3D tip dipole (unfitted)',
    mobileLabel: 'Raw 3D tip dipole (unfitted)',
    value: 0.5095,
    display: '+0.51',
    color: '#D6684F',
    bold: true,
    valColor: '#A63923',
  },
  {
    label: 'Commercial 3D (MOE, trained)',
    mobileLabel: 'Commercial 3D (MOE)',
    value: 0.4656,
    display: '+0.47',
    color: '#8D96A5',
    valColor: '#47505E',
  },
  {
    label: 'Antibody AI without training',
    mobileLabel: 'Antibody AI (untrained)',
    value: 0.1122,
    display: '+0.11',
    color: '#B5BCC8',
    valColor: '#646E7D',
    hideOnMobile: true,
  },
];

export interface ClinicalTestRow {
  model: string;
  clumping: string;
  stickiness: string;
  avg5: string;
  jain2017: string;
  highlight?: boolean;
  boldAvg5?: boolean;
}

export const BENCHMARK_CARD_B_ROWS: ReadonlyArray<ClinicalTestRow> = [
  {
    model: 'ThermoAb + AI (Blended)',
    clumping: '0.65',
    stickiness: '0.67',
    avg5: '0.49',
    jain2017: '0.52',
    highlight: true,
    boldAvg5: true,
  },
  {
    model: '3-AI ensemble (MultiLM)',
    clumping: '0.60',
    stickiness: '0.51',
    avg5: '0.45',
    jain2017: '0.38',
  },
  {
    model: 'AbLang2 (antibody AI)',
    clumping: '0.58',
    stickiness: '0.47',
    avg5: '0.44',
    jain2017: '0.34',
  },
  {
    model: 'Official #1 (ESM2 + TAP)',
    clumping: '0.44',
    stickiness: '0.41',
    avg5: '0.37',
    jain2017: '—',
    boldAvg5: true,
  },
  {
    model: 'ESM-2 650M',
    clumping: '0.46',
    stickiness: '0.44',
    avg5: '0.42',
    jain2017: '0.26',
  },
];

export interface TransferRow {
  test: string;
  mobileTest: string;
  cohort: string;
  thermoabVariant: string;
  ai: string;
  aiCollapsed?: boolean;
  thermoab: string;
  gain: string;
  showOnCompactMobile?: boolean;
}

export const BENCHMARK_CARD_C_ROWS: ReadonlyArray<TransferRow> = [
  {
    test: 'Jain 2024 stickiness (<90% NW)',
    mobileTest: 'Jain 2024 stickiness',
    cohort: 'n = 37',
    thermoabVariant: 'Sequence',
    ai: '+0.03',
    aiCollapsed: true,
    thermoab: '+0.61',
    gain: '+0.58',
    showOnCompactMobile: true,
  },
  {
    test: 'Jetha 2018 stickiness (<90% NW, 1 scaffold)',
    mobileTest: 'Jetha 2018 (1 scaffold)',
    cohort: 'n = 97',
    thermoabVariant: 'Blended 1D',
    ai: '+0.02',
    aiCollapsed: true,
    thermoab: '+0.51',
    gain: '+0.49',
    showOnCompactMobile: true,
  },
  {
    test: 'Jain 2017 → GDPa1 stickiness (<90% NW)',
    mobileTest: 'Jain 2017 → GDPa1 HIC',
    cohort: 'n = 105',
    thermoabVariant: 'Blended 3D',
    ai: '+0.26',
    thermoab: '+0.51',
    gain: '+0.25',
  },
  {
    test: 'GDPa1-disjoint → Jain 2017 stickiness (<90% NW)',
    mobileTest: 'Jain 2017 stickiness',
    cohort: 'n = 137',
    thermoabVariant: 'Blended 3D',
    ai: '+0.30',
    thermoab: '+0.69',
    gain: '+0.39',
    showOnCompactMobile: true,
  },
  {
    test: 'GDPa1-disjoint → Jain 2017 clumping (<90% NW)',
    mobileTest: 'Jain 2017 clumping',
    cohort: 'n = 137',
    thermoabVariant: 'Blended 3D',
    ai: '+0.52',
    thermoab: '+0.62',
    gain: '+0.10',
    showOnCompactMobile: true,
  },
];

export const GLOSSARY_ITEMS: ReadonlyArray<{ term: string; definition: string }> = [
  {
    term: 'Variable region (Fv)',
    definition:
      'The paired heavy (VH) and light (VL) tips at the arms of a Y-shaped antibody. They grab the drug target and drive most clumping risk.',
  },
  {
    term: 'Binding loops (H1–H3, L1–L3)',
    definition:
      'Six exposed loops (called CDRs) at the antibody tip. Oily or positively charged spots here make antibodies stick together.',
  },
  {
    term: 'Self-clumping (AC-SINS)',
    definition:
      'A lab test at blood pH 7.4 that spots antibodies pulling toward each other in liquid. It tracks nanoparticle color shift (Δλ_max), not clinical trial outcomes.',
  },
  {
    term: 'Surface stickiness (HIC)',
    definition:
      'A lab filter test that times how long an antibody clings to an oily column. Exposed greasy letters (W, Y, F, I, L) make antibodies stick.',
  },
  {
    term: 'Off-target binding (PR-CHO)',
    definition:
      'A lab test for unwanted sticking to cell membranes. Extra positive charge at the tip pulls the antibody onto negatively charged cell surfaces.',
  },
  {
    term: '3D tip dipole & pI',
    definition:
      'The charge gap from the base to the binding loops — a proposed cause of clumping. pI is the pH where the tip has zero net charge.',
  },
  {
    term: 'Heat stability (Tm2) & cell yield (Titer)',
    definition:
      'Tm2 is the heat level (°C) where the antibody unfolds, set mostly by IgG1/IgG2/IgG4 type. Titer measures how much antibody lab cells make.',
  },
  {
    term: 'Physics-guided blending',
    definition:
      'A smooth learned mix of 3D physics and AI, fit by nested cross-validation. It uses physics for surface tests, AI for cell yield, and IgG type for heat stability.',
  },
];

export const TECHNICAL_NOTES: ReadonlyArray<{ heading: string; body: string }> = [
  {
    heading: 'Zero-shot 3D physics (0 training labels)',
    body: 'On GDPa1 AC-SINS pH 7.4 (n = 242), ThermoAb-ZS (3D) scores ρ = +0.5518 (95% CI +0.458 to +0.636, p = 1.1 × 10⁻²⁰, AUC 0.7868). It beats all 13 official comparators reporting AC-SINS (best AI AbLang2 +0.5344; commercial MOE 3D +0.4656). The raw unfitted 3D axial tip dipole alone scores +0.5095 (beating 12 of 13, trailing AbLang2).',
  },
  {
    heading: '5-fold cluster cross-validation',
    body: 'All blended models use nested 5-fold cluster CV with zero test leaks. On GDPa1 Full-IgG (tip + constant IgG type), ThermoAb-Gate-3D reaches 0.4938 mean Spearman ρ across 5 tests (per-fold avg 0.4703), vs. 0.3693 mean Spearman ρ for the top official ESM-2 + TAP Ridge baseline. Separately, ThermoAb-Gate-3D scores 0.7913 red-flag AUC across the 5 tests. On strict Fv-only inputs it reaches 0.4561 mean ρ (vs. 0.4004 for MultiLM). On uniform-IgG1 Jain 2017 (n = 137), it reaches 0.5191 mean ρ across 9 tests.',
  },
  {
    heading: 'Cross-lab unseen antibody transfer (<90% NW)',
    body: 'External lab tests filter out any antibody with 90% or higher global Needleman–Wunsch match (match +1, mismatch −1, gap −2). Pure AbLang2 drops to +0.0319 on Jain 2024 HIC (n = 37) and +0.0204 on Jetha 2018 HIC (n = 97). ThermoAb holds +0.51 to +0.69 across the four HIC stickiness transfers and +0.6203 on 3D Jain 2017 clumping (AC-SINS). Strict <90% NW sequence-only Jain 2024 clumping (n = 37) is lower (+0.2302 best).',
  },
  {
    heading: 'Cohort scope & scientific limits',
    body: 'Jain 2017 shares 135/137 sequences with GDPa1 (133 matched ABB3 3D structures joined by Fv sequence), making it a cross-lab reassay on matched antibodies. Jetha 2018 contains 97 variants of one parent scaffold. All scores measure lab prep behavior, not clinical trial outcomes. Concept DOI: 10.5281/zenodo.24727880.',
  },
];
