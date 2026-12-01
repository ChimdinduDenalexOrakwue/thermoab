"""Primary published physical-chemistry scales for ThermoAb.

All residue-level thermodynamic, colloidal, electrostatic, and atomic geometry
constants are taken strictly from primary physical-chemistry literature
(1964-2023) with zero fitting to antibody developability assay labels.

References:
    1. Bondi, A. (1964). J. Phys. Chem. 68(3):441-451.
       van der Waals atomic radii for solvent-accessible surface area (SASA).
    2. Chou, P. Y., & Fasman, G. D. (1978). Adv. Enzymol. Relat. Areas Mol. Biol. 47:45-148.
       Conformational beta-sheet and alpha-helix parameters.
    3. Ikai, A. (1980). J. Biochem. 88(6):1895-1898.
       Aliphatic index and globular thermostability.
    4. Kyte, J., & Doolittle, R. F. (1982). J. Mol. Biol. 157(1):105-132.
       Hydropathy index.
    5. Black, S. D., & Mould, D. R. (1991). Anal. Biochem. 193(1):72-82.
       Normalized hydrophobicity scale used in Chennamsetty et al. (2009) PNAS SAP.
    6. Wimley, W. C., & White, S. H. (1996). Nat. Struct. Biol. 3(10):842-848;
       Wimley, W. C., Creamer, T. P., & White, S. H. (1996). Biochemistry 35:5109-5124;
       White, S. H., & Wimley, S. H. (1999). Annu. Rev. Biophys. Biomol. Struct. 28:319-365.
       Water-to-POPC bilayer interface (dG_wif) and water-to-octanol (dG_woct) transfer free energies.
    7. Pace, C. N., & Scholtz, J. M. (1998). Biophys. J. 75(1):422-427.
       Alpha-helix propensity scale.
    8. Bjellqvist, B., et al. (1993) / EMBOSS side-chain pKa values for Henderson-Hasselbalch titration.
    9. Tien, M. Z., et al. (2013). PLoS ONE 8(11):e80635.
       Theoretical maximum solvent-accessible surface areas (MaxASA, A^2) for Gly-X-Gly tripeptides.
   10. Tesei, G., & Lindorff-Larsen, K. (2023). Open Res. Europe 2:94.
       CALVADOS-2 coarse-grained stickiness parameter (lambda) fitted to monomeric IDP dimensions.
"""

from __future__ import annotations

import math
from typing import Dict

AA20: str = "ACDEFGHIKLMNPQRSTVWY"
AA_SET = frozenset(AA20)
AROMATIC_SET = frozenset("FWY")
HYDROPHOBIC_SET = frozenset("AILMFWVY")
POS_SET = frozenset("RK")
NEG_SET = frozenset("DE")

# Physical constants at 298 K, 150 mM NaCl
RT_KCAL: float = 0.5921868          # kcal/mol
BJERRUM_ANGSTROM: float = 7.155     # Bjerrum length in water at 298 K (Angstrom)
DEBYE_LENGTH_150MM: float = 7.85    # Debye screening length at 150 mM ionic strength (Angstrom)
KAPPA_DEBYE: float = 1.0 / DEBYE_LENGTH_150MM
WATER_PROBE_RADIUS: float = 1.4     # Angstrom

# Standard Henderson-Hasselbalch pKa values (EMBOSS / Lehninger consensus)
PKA_POS: Dict[str, float] = {
    "K": 10.5,
    "R": 12.5,
    "H": 6.0,
}
PKA_NEG: Dict[str, float] = {
    "D": 3.9,
    "E": 4.1,
    "C": 8.3,   # Applied only to unpaired free cysteines, not conserved disulfide Cys23/Cys104
    "Y": 10.1,
}
PKA_NTERM: float = 8.6
PKA_CTERM: float = 3.6


def residue_charge(aa: str, ph: float = 7.4, free_cys: bool = False) -> float:
    """Exact Henderson-Hasselbalch fractional charge for amino acid `aa` at `ph`."""
    if aa in PKA_POS:
        return 1.0 / (1.0 + 10.0 ** (ph - PKA_POS[aa]))
    if aa in PKA_NEG:
        if aa == "C" and not free_cys:
            return 0.0
        return -1.0 / (1.0 + 10.0 ** (PKA_NEG[aa] - ph))
    return 0.0


def terminal_charge(ph: float = 7.4) -> float:
    """Combined N-terminal (+1) and C-terminal (-1) Henderson-Hasselbalch charge."""
    q_n = 1.0 / (1.0 + 10.0 ** (ph - PKA_NTERM))
    q_c = -1.0 / (1.0 + 10.0 ** (PKA_CTERM - ph))
    return q_n + q_c


# CALVADOS-2 stickiness (Tesei & Lindorff-Larsen 2023)
# Notably captures guanidinium Arg (0.731) vs Lys (0.179) and W/Y/F aromatics vs D/E solubilizers.
CALVADOS_LAM: Dict[str, float] = {
    "R": 0.730762476752, "D": 0.041604048061, "N": 0.425585900979,
    "E": 0.000693546096, "K": 0.179021173899, "H": 0.466366729056,
    "Q": 0.393431855106, "S": 0.462541681161, "C": 0.561543509914,
    "G": 0.705884373367, "T": 0.371316297627, "A": 0.274329796904,
    "M": 0.530848113434, "Y": 0.977461144934, "V": 0.208376960817,
    "W": 0.989376474037, "L": 0.644000500778, "I": 0.542362361067,
    "P": 0.359312657636, "F": 0.867235898206,
}

# Wimley & White (1996) Water -> POPC bilayer interface transfer free energy (kcal/mol)
# Negative values = favorable membrane/hydrophobic partitioning; we also use -WW_IF as stickiness.
WW_IF: Dict[str, float] = {
    "A":  0.17, "R":  0.81, "N":  0.42, "D":  1.23, "C": -0.24,
    "Q":  0.58, "E":  2.02, "G":  0.01, "H":  0.17, "I": -0.31,
    "L": -0.56, "K":  0.99, "M": -0.23, "F": -1.13, "P":  0.45,
    "S":  0.13, "T":  0.14, "W": -1.85, "Y": -0.94, "V":  0.07,
}

# Wimley, Creamer & White (1996/1999) Water -> n-octanol whole-residue transfer free energy (kcal/mol)
WW_OCT: Dict[str, float] = {
    "A":  0.50, "R":  1.81, "N":  0.85, "D":  3.64, "C": -0.02,
    "Q":  0.77, "E":  3.63, "G":  1.15, "H":  0.11, "I": -1.12,
    "L": -1.25, "K":  2.80, "M": -0.67, "F": -1.71, "P":  0.14,
    "S":  0.46, "T":  0.25, "W": -2.09, "Y": -0.71, "V": -0.46,
}

# Black & Mould (1991) normalized hydrophobicity (0..1) centered around Gly (0.501)
# Original scale used by Chennamsetty et al. (2009, PNAS) for Spatial Aggregation Propensity (SAP).
BLACK_MOULD_RAW: Dict[str, float] = {
    "F": 1.000, "L": 0.943, "I": 0.943, "Y": 0.880, "W": 0.878,
    "V": 0.825, "M": 0.738, "P": 0.711, "C": 0.680, "A": 0.616,
    "G": 0.501, "T": 0.450, "S": 0.359, "K": 0.283, "Q": 0.251,
    "N": 0.236, "H": 0.165, "E": 0.043, "D": 0.028, "R": 0.000,
}
# Chennamsetty et al. (2009) SAP-centered Black & Mould scale: Gly = 0.0, Phe = +0.50, Arg = -0.50
BLACK_MOULD_SAP: Dict[str, float] = {
    aa: (val - BLACK_MOULD_RAW["G"]) for aa, val in BLACK_MOULD_RAW.items()
}

# Kyte & Doolittle (1982) hydropathy index
KD_HYDRO: Dict[str, float] = {
    "A":  1.8, "R": -4.5, "N": -3.5, "D": -3.5, "C":  2.5,
    "Q": -3.5, "E": -3.5, "G": -0.4, "H": -3.2, "I":  4.5,
    "L":  3.8, "K": -3.9, "M":  1.9, "F":  2.8, "P": -1.6,
    "S": -0.8, "T": -0.7, "W": -0.9, "Y": -1.3, "V":  4.2,
}

# Chou & Fasman (1978) conformational propensities
CF_BETA: Dict[str, float] = {
    "A": 0.83, "R": 0.93, "N": 0.89, "D": 0.54, "C": 1.19,
    "Q": 1.10, "E": 0.37, "G": 0.75, "H": 0.87, "I": 1.60,
    "L": 1.30, "K": 0.74, "M": 1.05, "F": 1.38, "P": 0.55,
    "S": 0.75, "T": 1.19, "W": 1.37, "Y": 1.47, "V": 1.70,
}
CF_ALPHA: Dict[str, float] = {
    "A": 1.42, "R": 0.98, "N": 0.67, "D": 1.01, "C": 0.70,
    "Q": 1.11, "E": 1.51, "G": 0.57, "H": 1.00, "I": 1.08,
    "L": 1.21, "K": 1.14, "M": 1.45, "F": 1.13, "P": 0.57,
    "S": 0.77, "T": 0.83, "W": 1.08, "Y": 0.69, "V": 1.06,
}

# Tien et al. (2013, PLoS ONE 8:e80635) theoretical MaxASA (A^2) for Gly-X-Gly tripeptides
TIEN_MAX_ASA: Dict[str, float] = {
    "A": 129.0, "R": 274.0, "N": 195.0, "D": 193.0, "C": 167.0,
    "E": 223.0, "Q": 225.0, "G": 104.0, "H": 224.0, "I": 197.0,
    "L": 201.0, "K": 236.0, "M": 224.0, "F": 240.0, "P": 159.0,
    "S": 155.0, "T": 172.0, "W": 285.0, "Y": 263.0, "V": 174.0,
}

# Bondi (1964) van der Waals radii (Angstrom) for heavy atoms
VDW_RADII: Dict[str, float] = {
    "C": 1.70,
    "N": 1.55,
    "O": 1.52,
    "S": 1.80,
    "P": 1.80,
    "H": 1.20,
    "SE": 1.90,
}

# Eisenberg & McLachlan (1986, Nature 319:199-203, Table 1)
# Atomic Solvation Parameters (ASP, cal mol^-1 A^-2) for transfer from apolar to water
# Positive = hydrophobic surface (favorable HIC / apolar burial); Negative = hydrophilic surface
ASP_EM86: Dict[str, float] = {
    "C": 16.0,          # Aliphatic & aromatic carbons
    "S": 21.0,          # Sulfur (Cys/Met)
    "NO_NEUTRAL": -6.0, # Uncharged N and O atoms
    "O_NEG": -24.0,     # Anionic carboxylate oxygens (Asp OD1/OD2, Glu OE1/OE2)
    "N_POS": -50.0,     # Cationic nitrogens (Lys NZ, Arg NE/NH1/NH2)
}

# Side-chain ionizable charge-center atom names (for exact 3D atomic dipole & Debye-Huckel)
CHARGE_ATOM_MAP: Dict[str, str] = {
    "K": "NZ",
    "R": "CZ",
    "D": "CG",
    "E": "CD",
    "H": "CE1",
    "Y": "OH",
    "C": "SG",
}

# Three-letter to one-letter amino acid code map for PDB parsing
AA3_TO_1: Dict[str, str] = {
    "ALA": "A", "CYS": "C", "ASP": "D", "GLU": "E", "PHE": "F",
    "GLY": "G", "HIS": "H", "ILE": "I", "LYS": "K", "LEU": "L",
    "MET": "M", "ASN": "N", "PRO": "P", "GLN": "Q", "ARG": "R",
    "SER": "S", "THR": "T", "VAL": "V", "TRP": "W", "TYR": "Y",
    "MSE": "M", "HID": "H", "HIE": "H", "HIP": "H", "CYX": "C",
}

# Canonical human immunoglobulin constant-region sequences (UniProt P01857, P01859, P01861, P01834, P0DOY2)
# Used exclusively in optional full-IgG (Track B) calculations; Fv-only (Track A) never touches these.
HUMAN_CONSTANT_SEQS: Dict[str, str] = {
    "IgG1": (
        "ASTKGPSVFPLAPSSKSTSGGTAALGCLVKDYFPEPVTVSWNSGALTSGVHTFPAVLQSSGLYSLSSVVTVPSSSLGTQTYICNVNHKPSNTKVDKKVEPKSCDKTHTCPPCP"
        "APELLGGPSVFLFPPKPKDTLMISRTPEVTCVVVDVSHEDPEVKFNWYVDGVEVHNAKTKPREEQYNSTYRVVSVLTVLHQDWLNGKEYKCKVSNKALPAPIEKTISKAK"
        "GQPREPQVYTLPPSRDELTKNQVSLTCLVKGFYPSDIAVEWESNGQPENNYKTTPPVLDSDGSFFLYSKLTVDKSRWQQGNVFSCSVMHEALHNHYTQKSLSLSPG"
    ),
    "IgG2": (
        "ASTKGPSVFPLAPCSRSTSESTAALGCLVKDYFPEPVTVSWNSGALTSGVHTFPAVLQSSGLYSLSSVVTVPSSNFGTQTYTCNVDHKPSNTKVDKTVERKCCVECPPCP"
        "APPVAGPSVFLFPPKPKDTLMISRTPEVTCVVVDVSHEDPEVQFNWYVDGVEVHNAKTKPREEQFNSTFRVVSVLTVVHQDWLNGKEYKCKVSNKGLPAPIEKTISKTK"
        "GQPREPQVYTLPPSREEMTKNQVSLTCLVKGFYPSDIAVEWESNGQPENNYKTTPPMLDSDGSFFLYSKLTVDKSRWQQGNVFSCSVMHEALHNHYTQKSLSLSPG"
    ),
    "IgG4": (
        "ASTKGPSVFPLAPCSRSTSESTAALGCLVKDYFPEPVTVSWNSGALTSGVHTFPAVLQSSGLYSLSSVVTVPSSSLGTKTYTCNVDHKPSNTKVDKRVESKYGPPCPPCP"
        "APEFLGGPSVFLFPPKPKDTLMISRTPEVTCVVVDVSQEDPEVQFNWYVDGVEVHNAKTKPREEQFNSTYRVVSVLTVLHQDWLNGKEYKCKVSNKGLPSSIEKTISKAK"
        "GQPREPQVYTLPPSQEEMTKNQVSLTCLVKGFYPSDIAVEWESNGQPENNYKTTPPVLDSDGSFFLYSRLTVDKSRWQQGNVFSCSVMHEALHNHYTQKSLSLSPG"
    ),
    "Kappa": (
        "RTVAAPSVFIFPPSDEQLKSGTASVVCLLNNFYPREAKVQWKVDNALQSGNSQESVTEQDSKDSTYSLSSTLTLSKADYEKHKVYACEVTHQGLSSPVTKSFNRGEC"
    ),
    "Lambda": (
        "GQPKAAPSVTLFPPSSEELQANKATLVCLISDFYPGAVTVAWKADSSPVKAGVETTTPSKQSNNKYAASSYLSLTPEQWKSHRSYSCQVTHEGSTVEKTVAPTECS"
    ),
}
