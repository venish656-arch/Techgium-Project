import React, { useState } from 'react';
import { Sparkles, ArrowLeft, Cpu } from 'lucide-react';

const EMBEDDED_PRESET = {
  name: 'Zone Body Controller ECU',
  targetMcu: 'NXP S32G3 (AUTOSAR Classic + Linux)',
  diagramNotes:
    'Architecture diagram shows External OBD-II/DoIP tester, CAN-FD body bus, UDS diagnostic handler, OTA bootloader flash, and JTAG debug header.',
  arxmlText: `<AR-PACKAGE>
  <SHORT-NAME>BodyController_SWCs</SHORT-NAME>
  <ELEMENTS>
    <APPLICATION-SW-COMPONENT-TYPE><SHORT-NAME>CAN_Bus_Interface_Swc</SHORT-NAME></APPLICATION-SW-COMPONENT-TYPE>
    <APPLICATION-SW-COMPONENT-TYPE><SHORT-NAME>UdsDiag_Service_Swc</SHORT-NAME></APPLICATION-SW-COMPONENT-TYPE>
    <APPLICATION-SW-COMPONENT-TYPE><SHORT-NAME>SecureBoot_OtaManager</SHORT-NAME></APPLICATION-SW-COMPONENT-TYPE>
  </ELEMENTS>
</AR-PACKAGE>`,
  firmwareText: `void Uds_ProcessPayload(const uint8_t *buf, uint16_t len) {
    char diagBuf[64];
    memcpy(diagBuf, buf, len); // CWE-120 candidate
}
bool Boot_VerifyImage(const OtaHeader_t *hdr) {
    return Crc32(hdr->data, hdr->len) == hdr->crc;
}`,
};

export function IngestArtifactsView({ onCreateModel, onCancel }) {
  const [name, setName] = useState('');
  const [targetMcu, setTargetMcu] = useState('');
  const [diagramNotes, setDiagramNotes] = useState('');
  const [arxmlText, setArxmlText] = useState('');
  const [firmwareText, setFirmwareText] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    onCreateModel({ name, targetMcu, diagramNotes, arxmlText, firmwareText });
  };

  return (
    <div className="flex-1 min-h-0 flex flex-col justify-between editorial-card rounded-xl p-5 space-y-3 overflow-hidden">
      {/* Header Row */}
      <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-200 shrink-0">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600 text-white">
            <Cpu className="h-5 w-5" />
          </div>
          <div>
            <h2 className="font-display text-base sm:text-lg font-bold text-slate-900">
              Ingest Embedded Artifacts &amp; Run ThreatForge Pipeline
            </h2>
            <p className="text-xs text-slate-500">
              Provide system topology, AUTOSAR XML, and C/C++ firmware to synthesize Hungarian matches and STRIDE attack trees.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={() => {
              setName(EMBEDDED_PRESET.name);
              setTargetMcu(EMBEDDED_PRESET.targetMcu);
              setDiagramNotes(EMBEDDED_PRESET.diagramNotes);
              setArxmlText(EMBEDDED_PRESET.arxmlText);
              setFirmwareText(EMBEDDED_PRESET.firmwareText);
            }}
            className="rounded-lg border border-blue-300 bg-blue-50 px-3.5 py-1.5 font-mono text-xs font-semibold text-blue-700 hover:bg-blue-100 cursor-pointer transition-colors"
          >
            Load Zone ECU Sample
          </button>
          <button
            type="button"
            onClick={onCancel}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-1.5 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Workspace
          </button>
        </div>
      </div>

      {/* Non-scrollable Form Grid */}
      <form onSubmit={handleSubmit} className="flex-1 min-h-0 flex flex-col justify-between gap-3">
        <div className="flex-1 min-h-0 flex flex-col gap-3">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 shrink-0">
            <div>
              <label className="block font-mono text-[11px] font-semibold uppercase text-slate-600 mb-1">
                Embedded System / ECU Name
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Telematics Control Unit (TCU)"
                className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:ring-2 focus:ring-blue-600/15 focus:outline-none transition-all"
              />
            </div>
            <div>
              <label className="block font-mono text-[11px] font-semibold uppercase text-slate-600 mb-1">
                Target MCU / RTOS
              </label>
              <input
                type="text"
                value={targetMcu}
                onChange={(e) => setTargetMcu(e.target.value)}
                placeholder="e.g., STM32H7 / AUTOSAR Classic"
                className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:ring-2 focus:ring-blue-600/15 focus:outline-none transition-all"
              />
            </div>
          </div>

          <div className="shrink-0">
            <label className="block font-mono text-[11px] font-semibold uppercase text-slate-600 mb-1">
              System Architecture Diagram / Bus Notes
            </label>
            <input
              type="text"
              required
              value={diagramNotes}
              onChange={(e) => setDiagramNotes(e.target.value)}
              placeholder="e.g., CAN-FD bus, UDS DoIP diagnostic ingress, OTA flash bootloader, JTAG port..."
              className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:ring-2 focus:ring-blue-600/15 focus:outline-none transition-all"
            />
          </div>

          <div className="flex-1 min-h-0 grid grid-cols-1 gap-3 lg:grid-cols-2">
            <div className="flex flex-col min-h-0">
              <label className="block font-mono text-[11px] font-semibold uppercase text-slate-600 mb-1 shrink-0">
                AUTOSAR XML (.arxml) Snippet
              </label>
              <textarea
                value={arxmlText}
                onChange={(e) => setArxmlText(e.target.value)}
                placeholder="<AR-PACKAGE>..."
                className="flex-1 min-h-0 w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 font-mono text-xs leading-relaxed text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:ring-2 focus:ring-blue-600/15 focus:outline-none transition-all resize-none"
              />
            </div>

            <div className="flex flex-col min-h-0">
              <label className="block font-mono text-[11px] font-semibold uppercase text-slate-600 mb-1 shrink-0">
                Embedded C/C++ Firmware Snippet
              </label>
              <textarea
                value={firmwareText}
                onChange={(e) => setFirmwareText(e.target.value)}
                placeholder="void Can_RxHandler(...) { ... }"
                className="flex-1 min-h-0 w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 font-mono text-xs leading-relaxed text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:ring-2 focus:ring-blue-600/15 focus:outline-none transition-all resize-none"
              />
            </div>
          </div>
        </div>

        <div className="flex items-center justify-end gap-3 pt-2.5 border-t border-slate-200 shrink-0">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-xl border border-slate-300 bg-white px-5 py-2 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
          >
            Cancel
          </button>
          <button
            type="submit"
            className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-6 py-2 font-mono text-xs font-semibold text-white shadow-sm hover:bg-blue-700 cursor-pointer transition-colors"
          >
            <Sparkles className="h-4 w-4" />
            Run Matching &amp; STRIDE Pipeline
          </button>
        </div>
      </form>
    </div>
  );
}
