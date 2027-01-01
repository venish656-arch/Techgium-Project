import React, { useEffect, useState } from 'react';
import {
  Edit3,
  Save,
  CheckCircle2,
  AlertTriangle,
  Plus,
  Trash2,
  Play,
  RefreshCw,
} from 'lucide-react';

export function ArchitectureReviewView({
  project,
  onSaveArchitecture,
  onConfirmAndAnalyze,
  isAnalyzing,
  searchQuery = '',
}) {
  const [isEditing, setIsEditing] = useState(!project.architecture_confirmed);
  const [components, setComponents] = useState(project.architecture?.components || []);
  const [interfaces, setInterfaces] = useState(project.architecture?.interfaces || []);

  useEffect(() => {
    setComponents(project.architecture?.components || []);
    setInterfaces(project.architecture?.interfaces || []);
    setIsEditing(!project.architecture_confirmed);
  }, [project.project_id, project.revision, project.architecture_confirmed]);

  const warnings = project.architecture?.warnings || [];

  const q = searchQuery.trim().toLowerCase();
  const filteredComponents = q
    ? components.filter((c) => `${c.name} ${c.type} ${c.zone}`.toLowerCase().includes(q))
    : components;
  const filteredInterfaces = q
    ? interfaces.filter((i) =>
        `${i.name} ${i.protocol} ${i.data_type} ${i.fields}`.toLowerCase().includes(q)
      )
    : interfaces;

  const handleComponentChange = (id, field, value) => {
    setComponents((prev) => prev.map((c) => (c.id === id ? { ...c, [field]: value } : c)));
  };

  const handleInterfaceChange = (id, field, value) => {
    setInterfaces((prev) => prev.map((i) => (i.id === id ? { ...i, [field]: value } : i)));
  };

  const handleAddComponent = () => {
    const newId = `comp-${Date.now()}`;
    setComponents((prev) => [
      ...prev,
      { id: newId, name: 'New_ECU_Component', type: 'AUTOSAR SWC', zone: 'Internal Mesh', summary: '' },
    ]);
    setIsEditing(true);
  };

  const handleDeleteComponent = (id) => {
    setComponents((prev) => prev.filter((c) => c.id !== id));
    setInterfaces((prev) => prev.filter((i) => i.source_id !== id && i.target_id !== id));
  };

  const handleAddInterface = () => {
    if (components.length < 2) return;
    const newId = `if-${Date.now()}`;
    setInterfaces((prev) => [
      ...prev,
      {
        id: newId,
        name: 'New_Interface',
        source_id: components[0].id,
        target_id: components[1].id,
        protocol: 'CAN-FD',
        direction: 'UNIDIRECTIONAL',
        data_type: 'Frame_t',
        fields: 'id, len, payload',
        confidence: 0.85,
        warnings: [],
      },
    ]);
    setIsEditing(true);
  };

  const handleDeleteInterface = (id) => {
    setInterfaces((prev) => prev.filter((i) => i.id !== id));
  };

  const buildUpdatedArch = () => ({
    ...project.architecture,
    components,
    interfaces,
  });

  const handleSave = () => {
    onSaveArchitecture(buildUpdatedArch());
    setIsEditing(false);
  };

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="editorial-card rounded-xl p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 font-mono text-xs font-semibold uppercase tracking-wider text-blue-700">
            Step 3–4 · Architecture Review &amp; Editing (T2 Output)
          </div>
          <h2 className="mt-1 font-display text-xl font-bold text-slate-900">
            Review &amp; Correct Extracted Components &amp; Interfaces
          </h2>
          <p className="mt-1 text-xs sm:text-sm text-slate-600">
            Verify extracted names, protocols, directions, data types, and confidence warnings before running source analysis. Editing resets prior analysis/validation results.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {!isEditing ? (
            <button
              type="button"
              onClick={() => setIsEditing(true)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              <Edit3 className="h-3.5 w-3.5" />
              Edit Architecture
            </button>
          ) : (
            <button
              type="button"
              onClick={handleSave}
              className="inline-flex items-center gap-1.5 rounded-lg border border-teal-300 bg-teal-50 px-4 py-2 font-mono text-xs font-semibold text-teal-800 hover:bg-teal-100 cursor-pointer"
            >
              <Save className="h-3.5 w-3.5" />
              Save Changes
            </button>
          )}

          <button
            type="button"
            disabled={isAnalyzing || components.length === 0}
            onClick={() => {
              const updated = buildUpdatedArch();
              onSaveArchitecture(updated);
              setIsEditing(false);
              onConfirmAndAnalyze(updated);
            }}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2.5 font-mono text-xs font-semibold text-white shadow-sm hover:bg-blue-700 disabled:opacity-50 cursor-pointer transition-colors"
          >
            {isAnalyzing ? (
              <RefreshCw className="h-4 w-4 animate-spin" />
            ) : (
              <Play className="h-4 w-4" />
            )}
            {isAnalyzing ? 'Analyzing Sources...' : 'Confirm & Run Source Analysis'}
          </button>
        </div>
      </div>

      {/* Extraction Warnings */}
      {warnings.length > 0 && (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 space-y-1.5">
          <div className="flex items-center gap-2 font-mono text-xs font-bold text-amber-800">
            <AlertTriangle className="h-4 w-4" />
            T2 Extraction Warnings ({warnings.length})
          </div>
          {warnings.map((w, idx) => (
            <p key={idx} className="text-xs text-amber-900 pl-6">
              • {w}
            </p>
          ))}
        </div>
      )}

      {/* Components Table */}
      <div className="editorial-card rounded-xl overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3.5 bg-slate-50/80 flex items-center justify-between">
          <h3 className="font-display text-sm font-bold text-slate-900">
            Extracted Components ({filteredComponents.length})
          </h3>
          <button
            type="button"
            onClick={handleAddComponent}
            className="inline-flex items-center gap-1 rounded-md border border-blue-200 bg-blue-50 px-2.5 py-1 font-mono text-xs font-semibold text-blue-700 hover:bg-blue-100 cursor-pointer"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Component
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 font-mono text-[11px] uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Component Name</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Trust Zone</th>
                {isEditing && <th className="px-4 py-3 text-right">Action</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 bg-white">
              {filteredComponents.map((comp) => (
                <tr key={comp.id}>
                  <td className="px-4 py-3 font-semibold text-slate-900">
                    {isEditing ? (
                      <input
                        type="text"
                        value={comp.name}
                        onChange={(e) => handleComponentChange(comp.id, 'name', e.target.value)}
                        className="w-full rounded border border-slate-300 px-2.5 py-1.5 text-xs focus:border-blue-600 focus:outline-none"
                      />
                    ) : (
                      comp.name
                    )}
                  </td>
                  <td className="px-4 py-3 text-slate-700">
                    {isEditing ? (
                      <input
                        type="text"
                        value={comp.type}
                        onChange={(e) => handleComponentChange(comp.id, 'type', e.target.value)}
                        className="w-full rounded border border-slate-300 px-2.5 py-1.5 text-xs focus:border-blue-600 focus:outline-none"
                      />
                    ) : (
                      comp.type
                    )}
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-700">
                    {isEditing ? (
                      <select
                        value={comp.zone}
                        onChange={(e) => handleComponentChange(comp.id, 'zone', e.target.value)}
                        className="rounded border border-slate-300 px-2.5 py-1.5 text-xs focus:border-blue-600 focus:outline-none"
                      >
                        <option value="Untrusted">Untrusted</option>
                        <option value="DMZ">DMZ</option>
                        <option value="Internal Mesh">Internal Mesh</option>
                        <option value="Privileged Mesh">Privileged Mesh</option>
                        <option value="Restricted Data Tier">Restricted Data Tier</option>
                      </select>
                    ) : (
                      comp.zone
                    )}
                  </td>
                  {isEditing && (
                    <td className="px-4 py-3 text-right">
                      <button
                        type="button"
                        onClick={() => handleDeleteComponent(comp.id)}
                        className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 cursor-pointer"
                        aria-label={`Delete ${comp.name}`}
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Interfaces Table */}
      <div className="editorial-card rounded-xl overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3.5 bg-slate-50/80 flex items-center justify-between">
          <h3 className="font-display text-sm font-bold text-slate-900">
            Extracted Interfaces ({filteredInterfaces.length})
          </h3>
          <button
            type="button"
            onClick={handleAddInterface}
            disabled={components.length < 2}
            className="inline-flex items-center gap-1 rounded-md border border-blue-200 bg-blue-50 px-2.5 py-1 font-mono text-xs font-semibold text-blue-700 hover:bg-blue-100 disabled:opacity-50 cursor-pointer"
          >
            <Plus className="h-3.5 w-3.5" />
            Add Interface
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 font-mono text-[11px] uppercase text-slate-500">
              <tr>
                <th className="px-3 py-3">Interface Name</th>
                <th className="px-3 py-3">Source</th>
                <th className="px-3 py-3">Destination</th>
                <th className="px-3 py-3">Protocol</th>
                <th className="px-3 py-3">Direction</th>
                <th className="px-3 py-3">Data Type</th>
                <th className="px-3 py-3">Fields</th>
                <th className="px-3 py-3">Confidence &amp; Warnings</th>
                {isEditing && <th className="px-3 py-3 text-right">Action</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 bg-white">
              {filteredInterfaces.map((iface) => {
                const src = components.find((c) => c.id === iface.source_id);
                const dst = components.find((c) => c.id === iface.target_id);
                const confPct = Math.round((iface.confidence || 0) * 100);

                return (
                  <tr key={iface.id}>
                    <td className="px-3 py-3 font-bold text-slate-900">
                      {isEditing ? (
                        <input
                          type="text"
                          value={iface.name}
                          onChange={(e) => handleInterfaceChange(iface.id, 'name', e.target.value)}
                          className="w-36 rounded border border-slate-300 px-2 py-1 text-xs focus:border-blue-600 focus:outline-none"
                        />
                      ) : (
                        iface.name
                      )}
                    </td>
                    <td className="px-3 py-3">
                      {isEditing ? (
                        <select
                          value={iface.source_id}
                          onChange={(e) => handleInterfaceChange(iface.id, 'source_id', e.target.value)}
                          className="w-36 rounded border border-slate-300 px-2 py-1 text-xs focus:border-blue-600 focus:outline-none"
                        >
                          {components.map((c) => (
                            <option key={c.id} value={c.id}>
                              {c.name}
                            </option>
                          ))}
                        </select>
                      ) : (
                        src?.name || iface.source_id
                      )}
                    </td>
                    <td className="px-3 py-3">
                      {isEditing ? (
                        <select
                          value={iface.target_id}
                          onChange={(e) => handleInterfaceChange(iface.id, 'target_id', e.target.value)}
                          className="w-36 rounded border border-slate-300 px-2 py-1 text-xs focus:border-blue-600 focus:outline-none"
                        >
                          {components.map((c) => (
                            <option key={c.id} value={c.id}>
                              {c.name}
                            </option>
                          ))}
                        </select>
                      ) : (
                        dst?.name || iface.target_id
                      )}
                    </td>
                    <td className="px-3 py-3 font-mono">
                      {isEditing ? (
                        <input
                          type="text"
                          value={iface.protocol}
                          onChange={(e) => handleInterfaceChange(iface.id, 'protocol', e.target.value)}
                          className="w-28 rounded border border-slate-300 px-2 py-1 text-xs focus:border-blue-600 focus:outline-none"
                        />
                      ) : (
                        iface.protocol
                      )}
                    </td>
                    <td className="px-3 py-3 font-mono">
                      {isEditing ? (
                        <select
                          value={iface.direction}
                          onChange={(e) => handleInterfaceChange(iface.id, 'direction', e.target.value)}
                          className="rounded border border-slate-300 px-2 py-1 text-xs focus:border-blue-600 focus:outline-none"
                        >
                          <option value="UNIDIRECTIONAL">UNIDIRECTIONAL</option>
                          <option value="BIDIRECTIONAL">BIDIRECTIONAL</option>
                        </select>
                      ) : (
                        <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold">
                          {iface.direction}
                        </span>
                      )}
                    </td>
                    <td className="px-3 py-3 font-mono text-blue-700">
                      {isEditing ? (
                        <input
                          type="text"
                          value={iface.data_type}
                          onChange={(e) => handleInterfaceChange(iface.id, 'data_type', e.target.value)}
                          className="w-28 rounded border border-slate-300 px-2 py-1 text-xs focus:border-blue-600 focus:outline-none"
                        />
                      ) : (
                        iface.data_type
                      )}
                    </td>
                    <td className="px-3 py-3 font-mono text-slate-600">
                      {isEditing ? (
                        <input
                          type="text"
                          value={iface.fields}
                          onChange={(e) => handleInterfaceChange(iface.id, 'fields', e.target.value)}
                          className="w-40 rounded border border-slate-300 px-2 py-1 text-xs focus:border-blue-600 focus:outline-none"
                        />
                      ) : (
                        iface.fields
                      )}
                    </td>
                    <td className="px-3 py-3">
                      <div className="flex items-center gap-1.5 font-mono">
                        <span
                          className={`font-bold ${
                            confPct >= 75 ? 'text-teal-700' : 'text-amber-700'
                          }`}
                        >
                          {confPct}%
                        </span>
                        {iface.warnings?.length > 0 && (
                          <span
                            title={iface.warnings.join('; ')}
                            className="inline-flex items-center gap-1 rounded bg-amber-50 border border-amber-200 px-1.5 py-0.5 text-[10px] text-amber-800"
                          >
                            <AlertTriangle className="h-3 w-3" />
                            {iface.warnings[0]}
                          </span>
                        )}
                      </div>
                    </td>
                    {isEditing && (
                      <td className="px-3 py-3 text-right">
                        <button
                          type="button"
                          onClick={() => handleDeleteInterface(iface.id)}
                          className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 cursor-pointer"
                          aria-label={`Delete ${iface.name}`}
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {project.architecture_confirmed && !isEditing && (
        <div className="flex items-center gap-2 rounded-xl border border-teal-200 bg-teal-50 px-4 py-3 text-xs font-semibold text-teal-800">
          <CheckCircle2 className="h-4 w-4" />
          Architecture confirmed (Revision {project.revision}). Ready for source analysis.
        </div>
      )}
    </div>
  );
}
