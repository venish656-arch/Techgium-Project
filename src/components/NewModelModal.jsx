import React, { useState } from 'react';
import { Sparkles, X } from 'lucide-react';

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

export function NewModelModal({ open, onClose, onCreateModel }) {
  const [name, setName] = useState('');
  const [targetMcu, setTargetMcu] = useState('');
  const [diagramNotes, setDiagramNotes] = useState('');
  const [arxmlText, setArxmlText] = useState('');
  const [firmwareText, setFirmwareText] = useState('');

  if (!open) return null;

  const handleSubmit = (e) => {
    e.preventDefault();
    onCreateModel({ name, targetMcu, diagramNotes, arxmlText, firmwareText });
    setName('');
    setTargetMcu('');
    setDiagramNotes('');
    setArxmlText('');
    setFirmwareText('');
    onClose();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-xs overflow-y-auto"
      role="dialog"
      aria-modal="true"
      aria-labelledby="ingest-title"
    >
      <div className="w-full max-w-2xl rounded-2xl border border-slate-800 bg-slate-900 shadow-2xl overflow-hidden my-auto">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-cyan-400" />
            <h2 id="ingest-title" className="font-display text-base font-bold text-white">
              Ingest Embedded Artifacts &amp; Run ThreatForge Pipeline
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white cursor-pointer"
            aria-label="Close modal"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-5 space-y-4">
          <div className="flex items-center justify-between gap-2 rounded-lg border border-slate-800 bg-slate-950/80 px-3 py-2">
            <span className="text-xs text-slate-300">
              Load a sample AUTOSAR + C firmware target to test the pipeline immediately:
            </span>
            <button
              type="button"
              onClick={() => {
                setName(EMBEDDED_PRESET.name);
                setTargetMcu(EMBEDDED_PRESET.targetMcu);
                setDiagramNotes(EMBEDDED_PRESET.diagramNotes);
                setArxmlText(EMBEDDED_PRESET.arxmlText);
                setFirmwareText(EMBEDDED_PRESET.firmwareText);
              }}
              className="shrink-0 rounded-md border border-cyan-500/40 bg-cyan-500/15 px-2.5 py-1 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25 cursor-pointer"
            >
              Load Zone ECU Sample
            </button>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="block font-mono text-[11px] uppercase text-slate-400 mb-1">
                Embedded System / ECU Name
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Telematics Control Unit (TCU)"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
              />
            </div>
            <div>
              <label className="block font-mono text-[11px] uppercase text-slate-400 mb-1">
                Target MCU / RTOS
              </label>
              <input
                type="text"
                value={targetMcu}
                onChange={(e) => setTargetMcu(e.target.value)}
                placeholder="e.g., STM32H7 / AUTOSAR Classic"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="block font-mono text-[11px] uppercase text-slate-400 mb-1">
              System Architecture Diagram / Bus Notes
            </label>
            <input
              type="text"
              required
              value={diagramNotes}
              onChange={(e) => setDiagramNotes(e.target.value)}
              placeholder="e.g., CAN-FD bus, UDS DoIP diagnostic ingress, OTA flash bootloader, JTAG port..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label className="block font-mono text-[11px] uppercase text-slate-400 mb-1">
                AUTOSAR XML (.arxml) Snippet
              </label>
              <textarea
                rows={4}
                value={arxmlText}
                onChange={(e) => setArxmlText(e.target.value)}
                placeholder="<AR-PACKAGE>..."
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-xs text-white placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
              />
            </div>

            <div>
              <label className="block font-mono text-[11px] uppercase text-slate-400 mb-1">
                Embedded C/C++ Firmware Snippet
              </label>
              <textarea
                rows={4}
                value={firmwareText}
                onChange={(e) => setFirmwareText(e.target.value)}
                placeholder="void Can_RxHandler(...) { ... }"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 font-mono text-xs text-white placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
              />
            </div>
          </div>

          <div className="flex items-center justify-end gap-2.5 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-700 px-4 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800 cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400 cursor-pointer"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Run Matching &amp; STRIDE Pipeline
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
