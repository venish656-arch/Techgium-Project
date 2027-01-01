export const STRIDE_CATEGORIES = [
  { id: 'Spoofing', short: 'S', label: 'Spoofing', summary: 'Forged CAN/DoIP frames, spoofing ECU identity or diagnostic testers' },
  { id: 'Tampering', short: 'T', label: 'Tampering', summary: 'Firmware image alteration, unauthenticated OTA writes, or bus payload manipulation' },
  { id: 'Repudiation', short: 'R', label: 'Repudiation', summary: 'Missing tamper-evident logging for diagnostic resets, flashing, or fault clearing' },
  { id: 'Information Disclosure', short: 'I', label: 'Information Disclosure', summary: 'Debug port (JTAG/SWD) memory readout, unencrypted NVM keys, or plaintext telemetry' },
  { id: 'Denial of Service', short: 'D', label: 'Denial of Service', summary: 'CAN bus-off flooding, watchdog starvation, or ISR queue exhaustion' },
  { id: 'Elevation of Privilege', short: 'E', label: 'Elevation of Privilege', summary: 'Diagnostic session bypass, memory corruption to supervisor/bootloader mode' },
];

export const SEVERITY_ORDER = {
  Critical: 4,
  High: 3,
  Medium: 2,
  Low: 1,
};

export const INITIAL_EMBEDDED_MODELS = [
  {
    id: 'adas-can-gateway',
    name: 'ADAS Central CAN-FD & DoIP Gateway ECU',
    targetMCU: 'Infineon AURIX TC397 (AUTOSAR Classic 4.4)',
    environment: 'HIL Virtual Bench',
    updatedAt: 'Analyzed today',
    description:
      'Automotive central gateway bridging external Ethernet DoIP diagnostics, ADAS Radar CAN-FD, Powertrain CAN, UDS diagnostic session manager, OTA Flash Bootloader, and Hardware Security Module (HSM).',
    artifacts: {
      diagram_summary: 'CV Detector identified 6 ECU blocks, 5 bus edges, 2 untrusted external interfaces (OBD-II / DoIP Eth).',
      armxml_file: 'CentralGateway_SystemExtract.arxml',
      armxml_snippet: `<AR-PACKAGE>
  <SHORT-NAME>Gateway_SWCs</SHORT-NAME>
  <ELEMENTS>
    <APPLICATION-SW-COMPONENT-TYPE>
      <SHORT-NAME>CanGateway_Swc</SHORT-NAME>
      <PORTS>
        <R-PORT-PROTOTYPE><SHORT-NAME>Rx_CanFd_Radar</SHORT-NAME></R-PORT-PROTOTYPE>
        <P-PORT-PROTOTYPE><SHORT-NAME>Tx_Can_Powertrain</SHORT-NAME></P-PORT-PROTOTYPE>
      </PORTS>
    </APPLICATION-SW-COMPONENT-TYPE>
    <APPLICATION-SW-COMPONENT-TYPE>
      <SHORT-NAME>UdsDiag_Manager</SHORT-NAME>
    </APPLICATION-SW-COMPONENT-TYPE>
  </ELEMENTS>
</AR-PACKAGE>`,
      firmware_file: 'src/firmware/uds_gateway_handlers.c',
      firmware_snippet: `// Static Analysis Highlights: CWE-120 / CWE-345 / CWE-798
void Uds_HandleDiagRequest(const uint8_t *rxBuf, uint16_t len) {
    uint8_t localFrame[64];
    /* [WARN TF-E01] Unchecked memcpy when len > 64 from DoIP/ISO-TP */
    memcpy(localFrame, rxBuf, len);
    if (rxBuf[0] == 0x27 && rxBuf[1] == 0x02) {
        /* [WARN TF-E02] Static XOR seed-key check without HSM RNG */
        if (memcmp(&rxBuf[2], STATIC_DIAG_KEY, 4) == 0) {
            g_SecurityUnlocked = 1U;
        }
    }
}

Std_ReturnType Ota_VerifyAndFlash(const OtaHeader_t *hdr, const uint8_t *img) {
    /* [WARN TF-E03] CRC32 integrity only; ECDSA signature skipped on fallback */
    if (hdr->magic == OTA_MAGIC && Crc32_Calc(img, hdr->size) == hdr->crc32) {
        return Flash_WriteBankB(img, hdr->size);
    }
    return E_NOT_OK;
}`,
    },
    trustBoundaries: [
      'OBD-II / DoIP Tester -> Gateway Edge',
      'Untrusted Infotainment Bus -> Safety-Critical Powertrain CAN',
      'Application Core -> HSM & Bootloader Flash',
    ],
    components: [
      {
        id: 'ecu-doip',
        name: 'DoIP / OBD-II Interface',
        source: 'CV Diagram + ARXML',
        type: 'External Interface',
        zone: 'Untrusted',
        bus: 'Ethernet DoIP (13400) / ISO-TP',
        summary: 'External diagnostic ingress accepting tester frames for UDS services and OTA.',
      },
      {
        id: 'ecu-cangw',
        name: 'CanGateway_Swc',
        source: 'AUTOSAR ARXML',
        type: 'AUTOSAR SWC',
        zone: 'DMZ',
        bus: 'CAN-FD 5Mbps <-> Powertrain CAN',
        summary: 'Routes ADAS perception frames and enforces PDU ID allowlists across buses.',
      },
      {
        id: 'ecu-uds',
        name: 'UdsDiag_Manager',
        source: 'AUTOSAR ARXML',
        type: 'Diagnostic Service',
        zone: 'Internal Mesh',
        bus: 'Internal RTE / ISO-TP',
        summary: 'Processes UDS 0x10 SessionControl, 0x27 SecurityAccess, and 0x31 RoutineControl.',
      },
      {
        id: 'ecu-ota',
        name: 'OtaBootloader_Swc',
        source: 'CV Diagram + ARXML',
        type: 'Bootloader',
        zone: 'Privileged Mesh',
        bus: 'Dual-Bank PFlash',
        summary: 'Stages dual-bank firmware updates and validates image headers prior to swap.',
      },
      {
        id: 'ecu-hsm',
        name: 'HsmCrypto_Driver',
        source: 'CV Diagram',
        type: 'Hardware Security',
        zone: 'Restricted Data Tier',
        bus: 'Internal HSM Mailbox',
        summary: 'Hardware-isolated AES-CMAC (SecOC), TRNG, and root key storage.',
      },
    ],
    firmware_functions: [
      {
        id: 'fn-doip',
        name: 'DoIP_RxSocketDispatch()',
        file: 'doip_transport.c:42',
        complexity: 11,
        findings: ['Unbounded ISO-TP reassembly buffer'],
      },
      {
        id: 'fn-cangw',
        name: 'CanGw_ForwardFrame()',
        file: 'can_gateway_rte.c:118',
        complexity: 8,
        findings: ['Missing SecOC CMAC verify on bridged IDs 0x210..0x24F'],
      },
      {
        id: 'fn-uds',
        name: 'Uds_HandleDiagRequest()',
        file: 'uds_gateway_handlers.c:14',
        complexity: 14,
        findings: ['CWE-120 memcpy stack overflow', 'CWE-798 hardcoded 0x27 key'],
      },
      {
        id: 'fn-ota',
        name: 'Ota_VerifyAndFlash()',
        file: 'uds_gateway_handlers.c:28',
        complexity: 9,
        findings: ['CWE-345 CRC32-only fallback without ECDSA-P256'],
      },
      {
        id: 'fn-hsm',
        name: 'Hsm_ComputeCmac()',
        file: 'hsm_secoc_drv.c:63',
        complexity: 6,
        findings: ['Clean mailbox interface; unused by CanGw_ForwardFrame'],
      },
    ],
    hungarian_matches: [
      {
        component_id: 'ecu-doip',
        function_id: 'fn-doip',
        confidence: 0.93,
        signal_link: 'SoAd_IfRxIndication -> DoIP_RxSocketDispatch',
        method: 'Hungarian Optimal Assignment (Token + Callgraph)',
      },
      {
        component_id: 'ecu-cangw',
        function_id: 'fn-cangw',
        confidence: 0.97,
        signal_link: 'Rx_CanFd_Radar -> CanIf_RxIndication',
        method: 'Hungarian Optimal Assignment (ARXML Port + AST)',
      },
      {
        component_id: 'ecu-uds',
        function_id: 'fn-uds',
        confidence: 0.95,
        signal_link: 'Dcm_Service27 -> Uds_HandleDiagRequest',
        method: 'Hungarian Optimal Assignment (UDS SID + Symbol)',
      },
      {
        component_id: 'ecu-ota',
        function_id: 'fn-ota',
        confidence: 0.91,
        signal_link: 'Bl_FlashRoutine -> Flash_WriteBankB',
        method: 'Hungarian Optimal Assignment (Memory Map + Symbol)',
      },
      {
        component_id: 'ecu-hsm',
        function_id: 'fn-hsm',
        confidence: 0.89,
        signal_link: 'SecOC_MacVerify -> Hsm_ComputeCmac',
        method: 'Hungarian Optimal Assignment (Crypto Driver API)',
      },
    ],
    threats: [
      {
        id: 'TF-E01',
        title: 'Stack Buffer Overflow in UDS Multi-Frame Diagnostic Handler',
        stride: 'Elevation of Privilege',
        severity: 'Critical',
        status: 'Open',
        component_id: 'ecu-uds',
        component_name: 'UdsDiag_Manager',
        function_name: 'Uds_HandleDiagRequest()',
        cwe: 'CWE-120',
        likelihood: 'High',
        impact: 'Critical',
        description:
          'Unchecked `memcpy(localFrame, rxBuf, len)` in `uds_gateway_handlers.c:17` allows oversized ISO-TP / DoIP diagnostic payloads (>64 bytes) to overwrite return addresses and gain privileged ECU execution.',
        mitigation:
          'Enforce `if (len > sizeof(localFrame)) return DCM_E_INCORRECTMESSAGELENGTH;` before copy, enable stack canaries (`-fstack-protector-strong`), and enable MPU non-executable stack regions.',
        control_code: 'Bounds Check + Stack Canary + MPU NX',
        attack_tree: {
          rootgoal: 'Arbitrary Code Execution on AURIX Gateway Core',
          gate: 'OR',
          branches: [
            {
              step: 'Send Oversized ISO-TP Diagnostic Frame via OBD-II/DoIP',
              gate: 'AND',
              leaves: [
                'Attacker reaches DoIP TCP 13400 / CAN ID 0x7DF',
                'DoIP_RxSocketDispatch forwards len > 64 bytes',
                'Uds_HandleDiagRequest executes unchecked memcpy()',
              ],
            },
            {
              step: 'Bypass MPU & Redirect Execution',
              gate: 'AND',
              leaves: [
                'Overwrite saved link register on stack',
                'Jump to attacker-controlled diagnostic buffer',
              ],
            },
          ],
        },
      },
      {
        id: 'TF-E02',
        title: 'UDS 0x27 SecurityAccess Bypass via Hardcoded Static Key',
        stride: 'Spoofing',
        severity: 'Critical',
        status: 'Open',
        component_id: 'ecu-uds',
        component_name: 'UdsDiag_Manager',
        function_name: 'Uds_HandleDiagRequest()',
        cwe: 'CWE-798',
        likelihood: 'High',
        impact: 'Critical',
        description:
          '`Uds_HandleDiagRequest()` validates Service 0x27 sub-function 0x02 against `STATIC_DIAG_KEY` without HSM TRNG challenge-response, letting attackers unlock privileged flash & routine services.',
        mitigation:
          'Replace static key compare with HSM-generated 128-bit random seed, AES-CMAC / ECDSA challenge verification, and exponential lockout after 3 failed attempts.',
        control_code: 'HSM Challenge-Response + Attempt Lockout',
        attack_tree: {
          rootgoal: 'Unlock Extended Diagnostic & Flash Programming Session',
          gate: 'AND',
          branches: [
            {
              step: 'Extract Static Key from Firmware Binary',
              gate: 'OR',
              leaves: [
                'Dump flash over exposed debug interface or OTA package',
                'Sniff single 0x27 challenge/response on CAN bus',
              ],
            },
            {
              step: 'Replay Fixed Key to Service 0x27',
              gate: 'AND',
              leaves: [
                'Transmit 0x10 0x02 (Programming Session)',
                'Send 0x27 0x02 + STATIC_DIAG_KEY -> g_SecurityUnlocked = 1',
              ],
            },
          ],
        },
      },
      {
        id: 'TF-E03',
        title: 'Unsigned OTA Firmware Injection via CRC32 Fallback',
        stride: 'Tampering',
        severity: 'Critical',
        status: 'In Progress',
        component_id: 'ecu-ota',
        component_name: 'OtaBootloader_Swc',
        function_name: 'Ota_VerifyAndFlash()',
        cwe: 'CWE-345',
        likelihood: 'Medium',
        impact: 'Critical',
        description:
          '`Ota_VerifyAndFlash()` accepts firmware images validated solely by `Crc32_Calc()` when signature flags are omitted, enabling persistent malicious firmware flashing.',
        mitigation:
          'Mandate asymmetric ECDSA-P256 signature verification anchored in immutable HSM OTP root keys plus anti-rollback monotonic version counters.',
        control_code: 'Mandatory ECDSA Secure Boot + Anti-Rollback',
        attack_tree: {
          rootgoal: 'Flash Persistent Malicious Firmware to Bank B',
          gate: 'AND',
          branches: [
            {
              step: 'Craft Trojanned Firmware Binary',
              gate: 'AND',
              leaves: [
                'Set hdr->magic = OTA_MAGIC',
                'Recompute valid CRC32 checksum over modified binary',
              ],
            },
            {
              step: 'Trigger Bootloader Write',
              gate: 'AND',
              leaves: [
                'Unlock UDS session (via TF-E02)',
                'Invoke Ota_VerifyAndFlash() -> Flash_WriteBankB()',
              ],
            },
          ],
        },
      },
      {
        id: 'TF-E04',
        title: 'Unauthenticated ADAS CAN-FD Frame Injection Across Gateway',
        stride: 'Spoofing',
        severity: 'High',
        status: 'Open',
        component_id: 'ecu-cangw',
        component_name: 'CanGateway_Swc',
        function_name: 'CanGw_ForwardFrame()',
        cwe: 'CWE-306',
        likelihood: 'High',
        impact: 'High',
        description:
          '`CanGw_ForwardFrame()` bridges safety-critical braking/steering arbitration IDs (`0x210..0x24F`) without invoking `Hsm_ComputeCmac()` SecOC freshness checks.',
        mitigation:
          'Enable AUTOSAR SecOC truncated CMAC (24-bit MAC + 8-bit freshness value) on safety-critical PDUs and isolate untrusted bus routing via strict PDU allowlists.',
        control_code: 'AUTOSAR SecOC CMAC + PDU Allowlist',
        attack_tree: {
          rootgoal: 'Inject Spoofed ADAS Braking/Torque Commands',
          gate: 'AND',
          branches: [
            {
              step: 'Inject Frame onto Ingress CAN-FD Segment',
              gate: 'OR',
              leaves: [
                'Compromised infotainment node transmits ID 0x214',
                'Physical OBD-II transceiver injection',
              ],
            },
            {
              step: 'Gateway Bridges Frame Unchecked',
              gate: 'AND',
              leaves: [
                'CanGw_ForwardFrame skips SecOC verification',
                'Powertrain ECU accepts spoofed torque delta',
              ],
            },
          ],
        },
      },
      {
        id: 'TF-E05',
        title: 'CAN Bus-Off Denial of Service via High-Priority Frame Flood',
        stride: 'Denial of Service',
        severity: 'High',
        status: 'Mitigated',
        component_id: 'ecu-doip',
        component_name: 'DoIP / OBD-II Interface',
        function_name: 'DoIP_RxSocketDispatch()',
        cwe: 'CWE-400',
        likelihood: 'High',
        impact: 'High',
        description:
          'Flooding arbitration ID `0x000` or malformed DoIP routing requests saturates gateway RX FIFOs and starves safety-critical cyclic PDUs.',
        mitigation:
          'Configure hardware CAN controller acceptance filters, per-port ingress token-bucket rate limiters, and bus-off auto-recovery isolation timers.',
        control_code: 'HW Acceptance Filters + Ingress Rate Caps',
        attack_tree: {
          rootgoal: 'Disrupt Real-Time Gateway Frame Delivery',
          gate: 'OR',
          branches: [
            {
              step: 'CAN Arbitration Starvation',
              gate: 'AND',
              leaves: [
                'Transmit continuous dominant ID 0x000 frames',
                'Lower-priority ADAS frames miss 10ms deadline',
              ],
            },
            {
              step: 'DoIP Socket Buffer Exhaustion',
              gate: 'AND',
              leaves: [
                'Open parallel DoIP TCP connections with incomplete headers',
              ],
            },
          ],
        },
      },
      {
        id: 'TF-E06',
        title: 'Unlogged Diagnostic Fault Clearing & Session Transitions',
        stride: 'Repudiation',
        severity: 'Medium',
        status: 'Open',
        component_id: 'ecu-hsm',
        component_name: 'HsmCrypto_Driver',
        function_name: 'Hsm_ComputeCmac()',
        cwe: 'CWE-778',
        likelihood: 'Medium',
        impact: 'Medium',
        description:
          'Clearing DTC fault memory (`0x14`) or flashing attempts do not record CMAC-authenticated security event logs in NVM.',
        mitigation:
          'Write signed security audit records (timestamp, tester ID, service ID, outcome) into circular NVM protected by `Hsm_ComputeCmac()`.',
        control_code: 'HSM-Signed Security Event NVM Log',
        attack_tree: {
          rootgoal: 'Erase Forensic Evidence of Unauthorized ECU Tampering',
          gate: 'AND',
          branches: [
            {
              step: 'Execute Diagnostic Clear / Reflash',
              gate: 'AND',
              leaves: [
                'Send UDS 0x14 ClearDiagnosticInformation',
                'No HSM-authenticated audit counter increments',
              ],
            },
          ],
        },
      },
    ],
    testCases: [
      {
        id: 'TC-CAN-01',
        threat_id: 'TF-E01',
        title: 'Oversized ISO-TP / DoIP UDS Payload Boundary Fuzzing (128B)',
        environment: 'QEMU AURIX + Virtual vcan0',
        targetFunction: 'Uds_HandleDiagRequest()',
        method: 'Send 128-byte UDS 0x27 payload over ISO-TP/DoIP and monitor stack canary & fault trap',
        expected: 'Reject with NRC 0x13 (incorrectMessageLengthOrInvalidFormat); zero stack corruption',
        last_run_status: 'Vulnerable',
        lastRunDuration: '1.4s',
        simulationLog: `[SIM vcan0] Connecting to DoIP target 10.42.0.10:13400...
[TX] Sending UDS payload len=128 bytes -> Uds_HandleDiagRequest()
[FAULT] Bus/Memory Trap: Stack frame overwrite detected at 0x70001F48 (retaddr=0x41414141)
[RESULT] VULNERABLE — TF-E01 reproduced (CWE-120 confirmed)`,
      },
      {
        id: 'TC-SEC-02',
        threat_id: 'TF-E02',
        title: 'UDS 0x27 Static Key Replay & Brute-Force Lockout Test',
        environment: 'Virtual CAN (vcan0) Diagnostic Harness',
        targetFunction: 'Uds_HandleDiagRequest()',
        method: 'Attempt 0x27 0x02 unlock using extracted constant key and 10 rapid invalid guesses',
        expected: 'Dynamic HSM seed required; NRC 0x36 (exceededNumberOfAttempts) after 3 tries',
        last_run_status: 'Vulnerable',
        lastRunDuration: '0.8s',
        simulationLog: `[SIM vcan0] Requesting 0x27 0x01 Seed...
[RX] 0x67 0x01 AA BB CC DD (static seed pattern)
[TX] Sending 0x27 0x02 + STATIC_DIAG_KEY
[RX] 0x67 0x02 (Positive Response — g_SecurityUnlocked = 1)
[RESULT] VULNERABLE — TF-E02 reproduced (Static key accepted without HSM RNG)`,
      },
      {
        id: 'TC-OTA-03',
        threat_id: 'TF-E03',
        title: 'Unsigned Firmware Image Flash Attempt (CRC32-Only Header)',
        environment: 'AURIX Flash Emulator (Bank B)',
        targetFunction: 'Ota_VerifyAndFlash()',
        method: 'Modify 4 bytes in firmware image, update CRC32, omit ECDSA signature, invoke flash routine',
        expected: 'Bootloader aborts with SEC_ERR_INVALID_SIG before Flash_WriteBankB()',
        last_run_status: 'Vulnerable',
        lastRunDuration: '2.1s',
        simulationLog: `[EMU] Staging unsigned binary image (size=262144, crc32=0x9E4A1102)...
[CALL] Ota_VerifyAndFlash(&hdr, imgBuf)
[WARN] ECDSA signature check skipped; CRC32 matched
[WRITE] Flash_WriteBankB() returned E_OK!
[RESULT] VULNERABLE — TF-E03 reproduced (Unsigned image flashed)`,
      },
      {
        id: 'TC-GW-04',
        threat_id: 'TF-E04',
        title: 'Unauthenticated ADAS Frame (0x214) Cross-Bus Injection',
        environment: 'Virtual CAN-FD Bus Bridge',
        targetFunction: 'CanGw_ForwardFrame()',
        method: 'Inject spoofed ADAS braking PDU 0x214 without SecOC CMAC trailer on untrusted bus',
        expected: 'CanGw_ForwardFrame drops frame and increments SecOC_AuthFailCounter',
        last_run_status: 'Vulnerable',
        lastRunDuration: '0.6s',
        simulationLog: `[SIM canfd1] Injecting ID=0x214 DLC=8 data=FF00A21000000000 (no SecOC MAC)
[OBS can0] Frame ID=0x214 observed on Powertrain CAN within 1.2ms!
[RESULT] VULNERABLE — TF-E04 reproduced (Frame bridged without CMAC verification)`,
      },
      {
        id: 'TC-DOS-05',
        threat_id: 'TF-E05',
        title: 'High-Priority CAN ID 0x000 Flood & Real-Time PDU Latency Check',
        environment: 'HIL Virtual Bus Stress Harness',
        targetFunction: 'DoIP_RxSocketDispatch()',
        method: 'Inject 4,000 frames/sec on ID 0x000 while measuring cyclic 10ms ADAS PDU jitter',
        expected: 'Hardware filter drops unauthorized ID 0x000; cyclic jitter < 1.5ms',
        last_run_status: 'Passed',
        lastRunDuration: '3.2s',
        simulationLog: `[SIM vcan0] Starting 4,000 fps flood on ID=0x000...
[MON] HW acceptance filter blocked 12,800 unauthorized frames
[MON] Cyclic 10ms ADAS PDU max jitter = 0.42ms (within 1.5ms SLA)
[RESULT] PASSED — TF-E05 mitigation verified`,
      },
      {
        id: 'TC-AUD-06',
        threat_id: 'TF-E06',
        title: 'Diagnostic Clear (0x14) Immutable Audit Log Verification',
        environment: 'Virtual NVM + HSM Simulator',
        targetFunction: 'Hsm_ComputeCmac()',
        method: 'Invoke UDS 0x14 ClearDiagnosticInformation and inspect NVM security audit ring',
        expected: 'Signed audit record appended with tester ID and HSM CMAC tag',
        last_run_status: 'Not Run',
        lastRunDuration: '—',
        simulationLog: `[INFO] Test case queued. Click "Run Test" to execute against HSM simulator.`,
      },
    ],
  },
  {
    id: 'smart-bms-controller',
    name: 'EV Smart Battery Management System (BMS)',
    targetMCU: 'STM32H743 (FreeRTOS Embedded C++)',
    environment: 'QEMU + Virtual CAN',
    updatedAt: 'Analyzed 1d ago',
    description:
      'High-voltage EV battery controller monitoring cell voltages via SPI AFE, reporting telemetry over CANopen, handling UART BMS service console, and enforcing thermal cutoff.',
    artifacts: {
      diagram_summary: 'CV Detector mapped 4 hardware/software blocks across SPI, CAN, and UART debug ports.',
      armxml_file: 'BMS_Controller_Extract.arxml',
      armxml_snippet: `<AR-PACKAGE>
  <SHORT-NAME>BMS_Core</SHORT-NAME>
  <ELEMENTS>
    <APPLICATION-SW-COMPONENT-TYPE><SHORT-NAME>CellMonitor_Swc</SHORT-NAME></APPLICATION-SW-COMPONENT-TYPE>
    <APPLICATION-SW-COMPONENT-TYPE><SHORT-NAME>ContactorSafety_Swc</SHORT-NAME></APPLICATION-SW-COMPONENT-TYPE>
  </ELEMENTS>
</AR-PACKAGE>`,
      firmware_file: 'src/bms/uart_cli_and_can.cpp',
      firmware_snippet: `void UartDebug_ParseCommand(const char *cmd) {
    char buf[48];
    /* [WARN TF-B01] Unbounded strcpy on UART maintenance port */
    strcpy(buf, cmd);
    if (strncmp(buf, "OVERRIDE_RELAY", 14) == 0) {
        Contactor_SetState(RELAY_CLOSED);
    }
}`,
    },
    trustBoundaries: [
      'Service UART / JTAG -> MCU Core',
      'Vehicle CAN Bus -> BMS Safety Logic',
      'MCU Core -> SPI Cell AFE Bus',
    ],
    components: [
      {
        id: 'bms-uart',
        name: 'UART Service & SWD Port',
        source: 'CV Diagram',
        type: 'Debug Interface',
        zone: 'Untrusted',
        bus: 'UART 115200 / SWD',
        summary: 'Factory calibration and diagnostic CLI port exposed on BMS enclosure header.',
      },
      {
        id: 'bms-can',
        name: 'CanIsoTp_Handler',
        source: 'AUTOSAR ARXML',
        type: 'AUTOSAR SWC',
        zone: 'DMZ',
        bus: 'CAN 500kbps',
        summary: 'Broadcasts State-of-Charge (SoC) and receives charger current limits.',
      },
      {
        id: 'bms-cell',
        name: 'CellMonitor_Swc',
        source: 'AUTOSAR ARXML',
        type: 'Safety Control',
        zone: 'Internal Mesh',
        bus: 'IsoSPI AFE',
        summary: 'Reads 96-cell voltage/temperature telemetry and triggers over-temp cutoff.',
      },
    ],
    firmware_functions: [
      {
        id: 'bfn-uart',
        name: 'UartDebug_ParseCommand()',
        file: 'uart_cli_and_can.cpp:12',
        complexity: 7,
        findings: ['CWE-120 strcpy overflow', 'Unauthenticated OVERRIDE_RELAY command'],
      },
      {
        id: 'bfn-can',
        name: 'BmsCan_ProcessChargeCmd()',
        file: 'bms_can_rx.cpp:84',
        complexity: 9,
        findings: ['Missing bounds check on requested charge current'],
      },
      {
        id: 'bfn-cell',
        name: 'CellMon_SampleAfeSpi()',
        file: 'afe_ltc6813_drv.cpp:51',
        complexity: 6,
        findings: ['Missing PEC CRC retry threshold alert'],
      },
    ],
    hungarian_matches: [
      {
        component_id: 'bms-uart',
        function_id: 'bfn-uart',
        confidence: 0.96,
        signal_link: 'UART_RxISR -> UartDebug_ParseCommand',
        method: 'Hungarian Optimal Assignment (Peripheral + AST)',
      },
      {
        component_id: 'bms-can',
        function_id: 'bfn-can',
        confidence: 0.94,
        signal_link: 'CanRx_ChargerLimit -> BmsCan_ProcessChargeCmd',
        method: 'Hungarian Optimal Assignment (ARXML Signal + Symbol)',
      },
      {
        component_id: 'bms-cell',
        function_id: 'bfn-cell',
        confidence: 0.92,
        signal_link: 'IsoSPI_ReadVoltages -> CellMon_SampleAfeSpi',
        method: 'Hungarian Optimal Assignment (Driver Callgraph)',
      },
    ],
    threats: [
      {
        id: 'TF-B01',
        title: 'Unauthenticated Relay Override & Buffer Overflow via UART CLI',
        stride: 'Elevation of Privilege',
        severity: 'Critical',
        status: 'Open',
        component_id: 'bms-uart',
        component_name: 'UART Service & SWD Port',
        function_name: 'UartDebug_ParseCommand()',
        cwe: 'CWE-120',
        likelihood: 'Medium',
        impact: 'Critical',
        description:
          'Production builds retain `OVERRIDE_RELAY` on the UART CLI with an unbounded `strcpy(buf, cmd)`, allowing physical attackers to force-close HV contactors.',
        mitigation:
          'Compile out `UartDebug_ParseCommand()` in production (`#ifdef DEV_BUILD`), blow STM32 RDP Level 2 debug fuses, and use bounded `strnlen` parsing.',
        control_code: 'Disable Prod Debug CLI + RDP Level 2',
        attack_tree: {
          rootgoal: 'Force-Close High-Voltage Contactor Bypassing Thermal Safety',
          gate: 'OR',
          branches: [
            {
              step: 'Send Unauthenticated CLI Command',
              gate: 'AND',
              leaves: ['Connect USB-UART adapter to header', 'Send "OVERRIDE_RELAY"'],
            },
            {
              step: 'Trigger Stack Overflow via >48B Input',
              gate: 'AND',
              leaves: ['strcpy() overwrites FreeRTOS task stack'],
            },
          ],
        },
      },
      {
        id: 'TF-B02',
        title: 'Spoofed Charger Current Limit Exceeding Cell Thermal Envelope',
        stride: 'Tampering',
        severity: 'High',
        status: 'Open',
        component_id: 'bms-can',
        component_name: 'CanIsoTp_Handler',
        function_name: 'BmsCan_ProcessChargeCmd()',
        cwe: 'CWE-20',
        likelihood: 'Medium',
        impact: 'High',
        description:
          'Charge limit CAN frames are accepted without plausibility clamping against internal cell temperature and SoC tables.',
        mitigation:
          'Clamp external current requests inside `CellMonitor_Swc` using hardware safety envelope limits and validate frame rolling counters + CRC8.',
        control_code: 'Safety Envelope Clamping + E2E CRC8',
        attack_tree: {
          rootgoal: 'Induce Over-Current Charging Condition',
          gate: 'AND',
          branches: [
            {
              step: 'Transmit Forged Charger CAN Frame',
              gate: 'AND',
              leaves: ['Inject max current setpoint on CAN 500kbps', 'BMS applies value without clamping'],
            },
          ],
        },
      },
      {
        id: 'TF-B03',
        title: 'SWD Debug Port Exposure Enabling Full Firmware Readout',
        stride: 'Information Disclosure',
        severity: 'High',
        status: 'Mitigated',
        component_id: 'bms-uart',
        component_name: 'UART Service & SWD Port',
        function_name: 'UartDebug_ParseCommand()',
        cwe: 'CWE-1191',
        likelihood: 'Medium',
        impact: 'High',
        description:
          'Unlocked SWD readout protection permits full flash extraction including calibration tables and proprietary algorithms.',
        mitigation:
          'Enable STM32 Readout Protection (RDP Level 2) in factory provisioning and permanently disable JTAG/SWD pins.',
        control_code: 'STM32 RDP Level 2 Provisioning',
        attack_tree: {
          rootgoal: 'Extract Full BMS Firmware Flash Binary',
          gate: 'AND',
          branches: [
            {
              step: 'Attach SWD Probe',
              gate: 'AND',
              leaves: ['Connect ST-Link to SWDIO/SWCLK test pads', 'Read internal flash 0x08000000'],
            },
          ],
        },
      },
    ],
    testCases: [
      {
        id: 'TC-BMS-01',
        threat_id: 'TF-B01',
        title: 'UART CLI OVERRIDE_RELAY & 96-Byte Overflow Probe',
        environment: 'QEMU STM32H7 + Virtual UART',
        targetFunction: 'UartDebug_ParseCommand()',
        method: 'Send "OVERRIDE_RELAY" and 96-byte string to UART RX handler',
        expected: 'Debug CLI disabled in production build; command ignored',
        last_run_status: 'Vulnerable',
        lastRunDuration: '0.7s',
        simulationLog: `[SIM UART0] TX: OVERRIDE_RELAY
[OBS] Contactor_SetState(RELAY_CLOSED) invoked!
[RESULT] VULNERABLE — TF-B01 reproduced`,
      },
      {
        id: 'TC-BMS-02',
        threat_id: 'TF-B02',
        title: 'Out-of-Range Charger Current CAN Frame Plausibility Test',
        environment: 'Virtual CAN (vcan0)',
        targetFunction: 'BmsCan_ProcessChargeCmd()',
        method: 'Inject CAN frame requesting 950A while cell temp = 48C',
        expected: 'BMS clamps charge current to 0A and raises thermal derating DTC',
        last_run_status: 'Not Run',
        lastRunDuration: '—',
        simulationLog: `[INFO] Ready to execute against virtual CAN harness.`,
      },
      {
        id: 'TC-BMS-03',
        threat_id: 'TF-B03',
        title: 'SWD Flash Readout Protection Verification',
        environment: 'OpenOCD Virtual Probe Check',
        targetFunction: 'UartDebug_ParseCommand()',
        method: 'Attempt SWD DAP memory read at 0x08000000',
        expected: 'DAP access denied (RDP Level 2 active)',
        last_run_status: 'Passed',
        lastRunDuration: '0.5s',
        simulationLog: `[OPENOCD] Polling SWD DAP...
[INFO] Target RDP Level 2 locked; memory read blocked
[RESULT] PASSED — TF-B03 verified`,
      },
    ],
  },
];
