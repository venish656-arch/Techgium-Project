import React, { useRef, useState } from 'react';
import {
  UploadCloud,
  FileCode2,
  FileImage,
  X,
  ArrowLeft,
  Cpu,
  AlertCircle,
  Sparkles,
  RefreshCw,
} from 'lucide-react';

const ARCH_EXTENSIONS = ['.png', '.jpg', '.jpeg', '.pdf', '.xml', '.arxml'];
const SOURCE_EXTENSIONS = ['.c', '.cpp', '.h'];
const MAX_SOURCE_FILES = 10;

function formatBytes(bytes) {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function hasValidExtension(filename, allowed) {
  const lower = filename.toLowerCase();
  return allowed.some((ext) => lower.endsWith(ext));
}

export function IngestArtifactsView({ onExtractProject, onCancel, isLoading }) {
  const [name, setName] = useState('');
  const [targetMcu, setTargetMcu] = useState('');
  const [description, setDescription] = useState('');
  const [architectureFile, setArchitectureFile] = useState(null);
  const [sourceFiles, setSourceFiles] = useState([]);
  const [archError, setArchError] = useState('');
  const [sourceError, setSourceError] = useState('');
  const [dragArch, setDragArch] = useState(false);
  const [dragSource, setDragSource] = useState(false);

  const archInputRef = useRef(null);
  const sourceInputRef = useRef(null);

  const handleArchitectureSelect = (files) => {
    setArchError('');
    const file = files?.[0];
    if (!file) return;
    if (!hasValidExtension(file.name, ARCH_EXTENSIONS)) {
      setArchError(
        `Unsupported architecture format "${file.name}". Allowed: ${ARCH_EXTENSIONS.join(', ')}`
      );
      return;
    }
    setArchitectureFile(file);
  };

  const handleSourceSelect = (files) => {
    setSourceError('');
    const incoming = Array.from(files || []);
    if (incoming.length === 0) return;

    const errors = [];
    const nextFiles = [...sourceFiles];

    for (const file of incoming) {
      if (!hasValidExtension(file.name, SOURCE_EXTENSIONS)) {
        errors.push(`Unsupported source file "${file.name}" (allowed: .c, .cpp, .h)`);
        continue;
      }
      if (nextFiles.some((f) => f.name.toLowerCase() === file.name.toLowerCase())) {
        errors.push(`Duplicate filename "${file.name}" skipped`);
        continue;
      }
      if (nextFiles.length >= MAX_SOURCE_FILES) {
        errors.push(`Maximum ${MAX_SOURCE_FILES} source files allowed`);
        break;
      }
      nextFiles.push(file);
    }

    if (errors.length > 0) {
      setSourceError(errors.join(' · '));
    }
    setSourceFiles(nextFiles);
  };

  const handleRemoveSource = (filename) => {
    setSourceError('');
    setSourceFiles((prev) => prev.filter((f) => f.name !== filename));
  };

  const handleLoadSampleFiles = () => {
    setArchError('');
    setSourceError('');
    setName('Zone Body Controller ECU');
    setTargetMcu('NXP S32G3 (AUTOSAR Classic + Linux)');
    setDescription(
      'Zone controller bridging OBD-II/DoIP diagnostics, CAN-FD body bus, and OTA bootloader.'
    );
    const sampleArxml = new File(
      [
        `<AR-PACKAGE><SHORT-NAME>BodyController_SWCs</SHORT-NAME><ELEMENTS><APPLICATION-SW-COMPONENT-TYPE><SHORT-NAME>UdsDiag_Service_Swc</SHORT-NAME></APPLICATION-SW-COMPONENT-TYPE></ELEMENTS></AR-PACKAGE>`,
      ],
      'BodyController_Extract.arxml',
      { type: 'application/xml' }
    );
    const sampleC1 = new File(
      [`void Uds_ProcessPayload(const uint8_t *buf, uint16_t len) { char diagBuf[64]; memcpy(diagBuf, buf, len); }`],
      'uds_service.c',
      { type: 'text/plain' }
    );
    const sampleC2 = new File(
      [`bool Boot_VerifyImage(const OtaHeader_t *hdr) { return Crc32(hdr->data, hdr->len) == hdr->crc; }`],
      'secure_boot.c',
      { type: 'text/plain' }
    );
    setArchitectureFile(sampleArxml);
    setSourceFiles([sampleC1, sampleC2]);
  };

  const canSubmit = Boolean(name.trim() && architectureFile && sourceFiles.length > 0 && !isLoading);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!name.trim()) return;
    if (!architectureFile) {
      setArchError('Please upload an architecture diagram or specification file.');
      return;
    }
    if (sourceFiles.length === 0) {
      setSourceError('Please upload at least one .c, .cpp, or .h firmware source file.');
      return;
    }
    onExtractProject({ name, targetMcu, description, architectureFile, sourceFiles });
  };

  return (
    <div className="editorial-card rounded-xl p-6 space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-200">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-600 text-white">
            <Cpu className="h-5 w-5" />
          </div>
          <div>
            <h2 className="font-display text-lg font-bold text-slate-900">
              Step 1–2: Create Project &amp; Upload Artifacts
            </h2>
            <p className="text-xs text-slate-600">
              Upload your architecture diagram/ARXML and up to 10 C/C++ firmware source files to extract the system model.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            onClick={handleLoadSampleFiles}
            className="rounded-lg border border-blue-300 bg-blue-50 px-3.5 py-2 font-mono text-xs font-semibold text-blue-700 hover:bg-blue-100 cursor-pointer transition-colors"
          >
            Load Sample Files
          </button>
          <button
            type="button"
            onClick={onCancel}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back
          </button>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5">
        {/* Project Metadata */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className="block font-mono text-xs font-semibold uppercase text-slate-600 mb-1.5">
              Project / ECU Name *
            </label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g., Zone Body Controller ECU"
              className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:outline-none"
            />
          </div>
          <div>
            <label className="block font-mono text-xs font-semibold uppercase text-slate-600 mb-1.5">
              Target MCU / Platform
            </label>
            <input
              type="text"
              value={targetMcu}
              onChange={(e) => setTargetMcu(e.target.value)}
              placeholder="e.g., Infineon AURIX TC397"
              className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:outline-none"
            />
          </div>
          <div>
            <label className="block font-mono text-xs font-semibold uppercase text-slate-600 mb-1.5">
              Short Description
            </label>
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="e.g., CAN-FD + DoIP gateway"
              className="w-full rounded-xl border border-slate-300 bg-slate-50 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:outline-none"
            />
          </div>
        </div>

        {/* Two Separate File Upload Sections */}
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          {/* 1. Architecture Diagram Upload */}
          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <FileImage className="h-4 w-4 text-blue-600" />
                <span className="font-display text-sm font-bold text-slate-900">
                  1. Architecture Diagram / Spec *
                </span>
              </div>
              <span className="font-mono text-[11px] text-slate-500">
                PNG, JPG, PDF, XML, ARXML
              </span>
            </div>

            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragArch(true);
              }}
              onDragLeave={() => setDragArch(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragArch(false);
                handleArchitectureSelect(e.dataTransfer.files);
              }}
              onClick={() => archInputRef.current?.click()}
              className={`rounded-xl border-2 border-dashed p-6 text-center cursor-pointer transition-colors ${
                dragArch
                  ? 'border-blue-600 bg-blue-50'
                  : 'border-slate-300 bg-white hover:border-blue-400 hover:bg-blue-50/30'
              }`}
            >
              <UploadCloud className="mx-auto h-8 w-8 text-blue-600" />
              <p className="mt-2 text-xs font-semibold text-slate-800">
                Drag &amp; drop architecture file here, or <span className="text-blue-600 underline">browse</span>
              </p>
              <p className="mt-1 font-mono text-[11px] text-slate-500">
                Single file (.png, .jpg, .jpeg, .pdf, .xml, .arxml)
              </p>
              <input
                ref={archInputRef}
                type="file"
                accept=".png,.jpg,.jpeg,.pdf,.xml,.arxml"
                className="hidden"
                onChange={(e) => {
                  handleArchitectureSelect(e.target.files);
                  e.target.value = '';
                }}
              />
            </div>

            {archError && (
              <div className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{archError}</span>
              </div>
            )}

            {architectureFile && (
              <div className="flex items-center justify-between gap-2 rounded-lg border border-blue-200 bg-white px-3.5 py-2.5">
                <div className="min-w-0">
                  <div className="truncate font-mono text-xs font-bold text-slate-900">
                    {architectureFile.name}
                  </div>
                  <div className="font-mono text-[11px] text-slate-500">
                    {formatBytes(architectureFile.size)}
                  </div>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <button
                    type="button"
                    onClick={() => archInputRef.current?.click()}
                    className="rounded border border-slate-200 px-2 py-1 font-mono text-[11px] font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
                  >
                    Replace
                  </button>
                  <button
                    type="button"
                    onClick={() => setArchitectureFile(null)}
                    className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 cursor-pointer"
                    aria-label="Remove architecture file"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              </div>
            )}
          </div>

          {/* 2. Firmware / Source Code Upload */}
          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <FileCode2 className="h-4 w-4 text-teal-600" />
                <span className="font-display text-sm font-bold text-slate-900">
                  2. Firmware / Source Code * ({sourceFiles.length}/{MAX_SOURCE_FILES})
                </span>
              </div>
              <span className="font-mono text-[11px] text-slate-500">.c, .cpp, .h</span>
            </div>

            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragSource(true);
              }}
              onDragLeave={() => setDragSource(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragSource(false);
                handleSourceSelect(e.dataTransfer.files);
              }}
              onClick={() => sourceInputRef.current?.click()}
              className={`rounded-xl border-2 border-dashed p-6 text-center cursor-pointer transition-colors ${
                dragSource
                  ? 'border-teal-600 bg-teal-50'
                  : 'border-slate-300 bg-white hover:border-teal-500 hover:bg-teal-50/30'
              }`}
            >
              <UploadCloud className="mx-auto h-8 w-8 text-teal-600" />
              <p className="mt-2 text-xs font-semibold text-slate-800">
                Drag &amp; drop firmware files here, or <span className="text-teal-700 underline">browse</span>
              </p>
              <p className="mt-1 font-mono text-[11px] text-slate-500">
                Multiple files allowed up to {MAX_SOURCE_FILES} (.c, .cpp, .h)
              </p>
              <input
                ref={sourceInputRef}
                type="file"
                multiple
                accept=".c,.cpp,.h"
                className="hidden"
                onChange={(e) => {
                  handleSourceSelect(e.target.files);
                  e.target.value = '';
                }}
              />
            </div>

            {sourceError && (
              <div className="flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{sourceError}</span>
              </div>
            )}

            {sourceFiles.length > 0 && (
              <div className="max-h-40 overflow-y-auto space-y-1.5 pr-1">
                {sourceFiles.map((file) => (
                  <div
                    key={file.name}
                    className="flex items-center justify-between gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2"
                  >
                    <div className="min-w-0 flex items-center gap-2">
                      <FileCode2 className="h-3.5 w-3.5 text-teal-600 shrink-0" />
                      <span className="truncate font-mono text-xs font-semibold text-slate-900">
                        {file.name}
                      </span>
                      <span className="font-mono text-[11px] text-slate-500 shrink-0">
                        ({formatBytes(file.size)})
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleRemoveSource(file.name)}
                      className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 cursor-pointer shrink-0"
                      aria-label={`Remove ${file.name}`}
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Footer Submit */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-slate-200">
          <span className="font-mono text-xs text-slate-500">
            {canSubmit
              ? 'Ready to extract architecture for review.'
              : 'Required: Project Name, 1 Architecture file, and at least 1 Source file.'}
          </span>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={onCancel}
              className="rounded-xl border border-slate-300 bg-white px-5 py-2.5 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={!canSubmit}
              className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-6 py-2.5 font-mono text-xs font-semibold text-white shadow-sm hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer transition-colors"
            >
              {isLoading ? (
                <RefreshCw className="h-4 w-4 animate-spin" />
              ) : (
                <Sparkles className="h-4 w-4" />
              )}
              {isLoading ? 'Extracting Architecture...' : 'Extract Architecture for Review'}
            </button>
          </div>
        </div>
      </form>
    </div>
  );
}
