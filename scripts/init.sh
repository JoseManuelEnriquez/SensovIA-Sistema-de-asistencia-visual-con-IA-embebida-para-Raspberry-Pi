#!/bin/bash

# --- COMPROBACION CONEXION AURICULAR ---

MAC_CASCOS="08:F0:B6:CD:F0:6A"
INFO=$(bluetoothctl info "$MAC_CASCOS")

# Verifica que el dispositivo existe
if [ -z "$INFO" ]; then
    echo "Error: No se encontro ningun dispositivo con la MAC $MAC_CASCOS."
    exit 1
fi

# Comprobar que esta conectado
if echo "$INFO" | grep -q "Connected: yes"; then 
    echo "Status: Conectado"
else
    echo "Status: Desconectado. Intentando reconexion..."
    
    OUTPUT=$(bluetoothctl connect "$MAC_CASCOS")

    sleep3

    if echo "$OUTPUT" | grep -q "Connection successful"; then
        echo "Status: Conectado"
    else
        echo "Error critico: Abortar conexion"
        exit 1
    fi
fi

# --- INICIALIZACION DEL SISTEMA ---

cd /home/raspberry/workspace/TFG
source .venv/bin/activate
python src/main.py