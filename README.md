# Frequency Sweep

Mesure de courant en balayage fréquentiel via deux multimètres SDM3065X et un générateur SDG2122X.

## Instruments

| Appareil | Modèle | Connexion |
|---|---|---|
| Générateur de fonction | Siglent SDG2122X | Ethernet (VXI-11) |
| Multimètre 1 | Siglent SDM3065X | Ethernet (VXI-11) |
| Multimètre 2 | Siglent SDM3065X | Ethernet (VXI-11) |

> L'adresse IP de chaque appareil se configure dans son menu réseau :
> - SDG2122X : `Utility → System Setting → I/O → LAN`
> - SDM3065X : `Utility → Remote Interface → LAN`

## Installation

```bash
# Créer le venv et installer les dépendances
uv sync
```

## Lancer

```bash
uv run frequency_sweep.py
```
