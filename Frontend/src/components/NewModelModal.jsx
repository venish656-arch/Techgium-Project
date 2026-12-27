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
      className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 bg-slate-900/55 backdrop-blur-xs overflow-y-auto"
      role="dialog"
      aria-modal="true"
      aria-labelledby="ingest-title"
    >
      <div className="w-[95vw] max-w-5xl rounded-2xl border border-slate-200 bg-white shadow-2xl overflow-hidden my-auto">
        <div className="flex items-center justify-between border-b border-slate-200 px-7 py-5 bg-slate-50/80">
          <div className="flex items-center gap-2.5">
            <Sparkles className="h-5 w-5 text-blue-600" />
            <h2 id="ingest-title" className="font-display text-lg font-bold text-slate-900">
              Ingest Embedded Artifacts &amp; Run ThreatForge Pipeline
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-200/70 hover:text-slate-900 cursor-pointer"
            aria-label="Close modal"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="p-7 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-blue-200 bg-blue-50/60 px-4 py-3">
            <span className="text-sm text-slate-700">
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
              className="shrink-0 rounded-lg border border-blue-300 bg-white px-3.5 py-1.5 font-mono text-xs font-semibold text-blue-700 hover:bg-blue-50 cursor-pointer transition-colors"
            >
              Load Zone ECU Sample
            </button>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label className="block font-mono text-xs font-semibold uppercase text-slate-600 mb-1.5">
                Embedded System / ECU Name
              </label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="e.g., Telematics Control Unit (TCU)"
                className="w-full rounded-xl border border-slate-300 bg-slate-50 px-4 py-3 text-base text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:ring-2 focus:ring-blue-600/15 focus:outline-none transition-all"
              />
            </div>
            <div>
              <label className="block font-mono text-xs font-semibold uppercase text-slate-600 mb-1.5">
                Target MCU / RTOS
              </label>
              <input
                type="text"
                value={targetMcu}
                onChange={(e) => setTargetMcu(e.target.value)}
                placeholder="e.g., STM32H7 / AUTOSAR Classic"
                className="w-full rounded-xl border border-slate-300 bg-slate-50 px-4 py-3 text-base text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:ring-2 focus:ring-blue-600/15 focus:outline-none transition-all"
              />
            </div>
          </div>

          <div>
            <label className="block font-mono text-xs font-semibold uppercase text-slate-600 mb-1.5">
              System Architecture Diagram / Bus Notes
            </label>
            <input
              type="text"
              required
              value={diagramNotes}
              onChange={(e) => setDiagramNotes(e.target.value)}
              placeholder="e.g., CAN-FD bus, UDS DoIP diagnostic ingress, OTA flash bootloader, JTAG port..."
              className="w-full rounded-xl border border-slate-300 bg-slate-50 px-4 py-3 text-base text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:ring-2 focus:ring-blue-600/15 focus:outline-none transition-all"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <div>
              <label className="block font-mono text-xs font-semibold uppercase text-slate-600 mb-1.5">
                AUTOSAR XML (.arxml) Snippet
              </label>
              <textarea
                rows={9}
                value={arxmlText}
                onChange={(e) => setArxmlText(e.target.value)}
                placeholder="<AR-PACKAGE>..."
                className="w-full rounded-xl border border-slate-300 bg-slate-50 px-4 py-3 font-mono text-sm leading-relaxed text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:ring-2 focus:ring-blue-600/15 focus:outline-none transition-all"
              />
            </div>

            <div>
              <label className="block font-mono text-xs font-semibold uppercase text-slate-600 mb-1.5">
                Embedded C/C++ Firmware Snippet
              </label>
              <textarea
                rows={9}
                value={firmwareText}
                onChange={(e) => setFirmwareText(e.target.value)}
                placeholder="void Can_RxHandler(...) { ... }"
                className="w-full rounded-xl border border-slate-300 bg-slate-50 px-4 py-3 font-mono text-sm leading-relaxed text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:ring-2 focus:ring-blue-600/15 focus:outline-none transition-all"
              />
            </div>
          </div>

          <div className="flex items-center justify-end gap-3 pt-2 border-t border-slate-100">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-slate-300 bg-white px-5 py-2.5 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-6 py-2.5 font-mono text-xs font-semibold text-white shadow-sm hover:bg-blue-700 cursor-pointer transition-colors"
            >
              <Sparkles className="h-4 w-4" />
              Run Matching &amp; STRIDE Pipeline
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
