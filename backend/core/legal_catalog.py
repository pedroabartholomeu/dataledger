# Catálogo inicial de controles técnicos Art. 32 RGPD mapeados a ISO 27001:2022 y ENS
TECHNICAL_CONTROLS_CATALOG: dict[str, dict] = {
    "CTRL-RBAC": {
        "id": "CTRL-RBAC",
        "name": "Control de acceso basado en roles (mínimo privilegio)",
        "category": "access_control",
        "gdpr_ref": "Art. 32.1.b RGPD",
        "iso27001_ref": "A.5.15 / A.8.3",
        "ens_ref": "op.acc.1 / op.acc.4",
    },
    "CTRL-BACKUP": {
        "id": "CTRL-BACKUP",
        "name": "Copias de seguridad periódicas con pruebas de restauración",
        "category": "resilience",
        "gdpr_ref": "Art. 32.1.c RGPD",
        "iso27001_ref": "A.8.13",
        "ens_ref": "mp.info.6",
    },
    "CTRL-MFA": {
        "id": "CTRL-MFA",
        "name": "Autenticación multifactor (MFA) en accesos administrativos y remotos",
        "category": "access_control",
        "gdpr_ref": "Art. 32.1.b RGPD",
        "iso27001_ref": "A.8.5",
        "ens_ref": "op.acc.5",
    },
    "CTRL-ENC-REST": {
        "id": "CTRL-ENC-REST",
        "name": "Cifrado de datos en reposo (AES-256 o equivalente)",
        "category": "cryptography",
        "gdpr_ref": "Art. 32.1.a RGPD",
        "iso27001_ref": "A.8.24",
        "ens_ref": "mp.si.2",
    },
    "CTRL-ENC-TRANSIT": {
        "id": "CTRL-ENC-TRANSIT",
        "name": "Cifrado de comunicaciones en tránsito (TLS 1.2/1.3)",
        "category": "cryptography",
        "gdpr_ref": "Art. 32.1.a RGPD",
        "iso27001_ref": "A.8.24",
        "ens_ref": "mp.com.2",
    },
    "CTRL-AUDIT-LOG": {
        "id": "CTRL-AUDIT-LOG",
        "name": "Registro inmutable de accesos y operaciones sobre datos personales",
        "category": "monitoring",
        "gdpr_ref": "Art. 32.1.d RGPD",
        "iso27001_ref": "A.8.15",
        "ens_ref": "op.exp.8",
    },
}

VAGUE_RETENTION_TERMS: list[str] = [
    "indefinido",
    "indefinidamente",
    "el tiempo necesario",
    "tiempo necesario",
    "sin definir",
    "pendiente",
    "por determinar",
]
