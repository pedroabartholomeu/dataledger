export function buildBottleneckFollowupEmail(params: {
  department: string;
  overdueCount: number;
  openCount: number;
}): string {
  return (
    `Asunto: Seguimiento urgente — Solicitudes ARSOPOL pendientes (${params.department})\n\n` +
    `Hola equipo de ${params.department},\n\n` +
    `Desde la Oficina del DPO hemos detectado ${params.overdueCount} solicitud(es) ARSOPOL vencida(s) ` +
    `y ${params.openCount} abierta(s) asignadas a vuestro departamento.\n\n` +
    `Conforme al artículo 12.3 del RGPD, el plazo máximo legal de respuesta es de un (1) mes natural. ` +
    `Por favor, confirmad hoy la extracción de datos o si existe motivo técnico para valorar una prórroga.\n\n` +
    `Gracias por vuestra colaboración.\nOficina del DPO — DataLedger`
  );
}

export function buildVendorDpaFollowupEmail(params: {
  vendorId: string;
  vendorName: string;
  dpaStatus: string;
}): string {
  return (
    `Asunto: Regularización de contrato DPA (Art. 28 RGPD) — ${params.vendorName} (${params.vendorId})\n\n` +
    `Estimado equipo de ${params.vendorName},\n\n` +
    `En nuestra revisión de encargados del tratamiento consta que el acuerdo de encargo (DPA) ` +
    `se encuentra en estado "${params.dpaStatus}".\n\n` +
    `Conforme al artículo 28.3 del RGPD, necesitamos formalizar la firma del DPA actualizado ` +
    `(incluyendo Anexo de subencargados y plazo de notificación de brechas) antes de continuar con el tratamiento.\n\n` +
    `Quedamos a disposición para revisar el borrador.\nOficina del DPO — DataLedger`
  );
}

export function buildTrainingFollowupEmail(params: {
  sessionId: string;
  title: string;
  targetGroup: string;
  nextRenewalUtc: string;
}): string {
  return (
    `Asunto: Renovación de formación obligatoria (Art. 39.1.b RGPD) — ${params.title} (${params.sessionId})\n\n` +
    `Hola responsables de ${params.targetGroup},\n\n` +
    `La sesión de concienciación "${params.title}" (${params.sessionId}) tiene fecha de renovación ` +
    `${params.nextRenewalUtc} y requiere actualización para mantener el cumplimiento del artículo 39.1.b del RGPD.\n\n` +
    `Por favor, coordinad la nueva convocatoria y remitid el código de acta agregada (sin datos personales).\n\n` +
    `Gracias.\nOficina del DPO — DataLedger`
  );
}
