#!/usr/bin/env python3
"""A fail-closed receipt-completeness gate, not a physical calibration validator.

READY means that a declared recorded-channel numerical calculation may start.
It never means that a work tolerance is certified, or that evidence is true.
Declared evidence identifiers are checked against a reviewed SHA256 allow-list
supplied by the reviewer. The reviewer must separately verify evidence bytes;
this cannot replace review of measurement validity or enforcement.
The required direct comparator is this study's review policy, not a mathematical
necessity for every valid radius-based certificate.
"""
from __future__ import annotations
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
import hashlib
import json

HERE=Path(__file__).resolve().parent

def gate(receipt, reviewed_evidence_hashes):
    failures=[]
    def need(condition,reason):
        if not condition: failures.append(reason)
    def bound(name):
        value=receipt.get(name)
        try:
            number=Fraction(value) if isinstance(value,(str,int)) and not isinstance(value,bool) else None
        except (ValueError,ZeroDivisionError):
            number=None
        need(number is not None and number>=0, 'missing_or_invalid_'+name)
        return number
    need(receipt.get('target_kind')=='stored_native_polygon','undeclared_or_changed_target')
    need(receipt.get('phase_coordinate')=='normalized_native_index','unsupported_or_unjustified_phase_mapping')
    need(isinstance(receipt.get('native_count'),int) and receipt['native_count']>=3,'missing_native_grid')
    need(receipt.get('hidden_target_forces_used_for_radius') is False,'radius_depends_on_hidden_force_or_is_unknown')
    need(receipt.get('physical_work_claim') is False,'physical_work_requires_separate_validated_measurement_model')
    need(receipt.get('input_envelope_basis') in ('enforced_encoded_range','independently_reviewed_deterministic_bound'),
         'input_envelope_is_not_independent_deterministic_evidence')
    need(receipt.get('boundary_condition') in ('enforced_cyclic','enforced_zero_state','independently_bounded_state'),
         'unknown_filter_boundary_or_state')
    if receipt.get('boundary_condition')=='independently_bounded_state':
        bound('initial_state_bound')
    need(receipt.get('operator_is_exact_or_bounded') is True,'unknown_operator_mismatch')
    for name in ('input_amplitude_bound','quantization_abs_bound','arithmetic_abs_bound','model_mismatch_abs_bound'):
        bound(name)
    for field in ('input_evidence_sha256','operator_evidence_sha256','boundary_evidence_sha256',
                  'geometry_evidence_sha256','radius_derivation_sha256'):
        sha=receipt.get(field)
        need(isinstance(sha,str) and sha in reviewed_evidence_hashes,'unreviewed_'+field)
    if receipt.get('work_target')=='raw_recorded_work':
        bound('raw_work_distortion_bound')
        sha=receipt.get('raw_work_bridge_sha256')
        need(isinstance(sha,str) and sha in reviewed_evidence_hashes,'missing_reviewed_raw_work_bridge')
    else:
        need(receipt.get('work_target')=='filtered_recorded_work','undefined_work_target')
    need(receipt.get('direct_same_information_comparator') is True,'missing_direct_same_information_comparator')
    return {'status':'HOLD' if failures else 'READY_FOR_RECORDED_NUMERICAL_CHECK',
            'failures':failures,'work_certificate_issued':False,'physical_calibration_established':False,
            'scope':'receipt completeness only; external evidence truth and numerical precision require separate verification'}

def run_controls():
    paths=[HERE/'PROTOCOL.json',HERE/'outputs/OPERATOR_BOUNDS.json']
    hashes={str(p.name):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    reviewed=set(hashes.values())
    psha=hashes['PROTOCOL.json']; bsha=hashes['OPERATOR_BOUNDS.json']
    valid={'target_kind':'stored_native_polygon','phase_coordinate':'normalized_native_index','native_count':8,
           'hidden_target_forces_used_for_radius':False,'physical_work_claim':False,
           'input_envelope_basis':'enforced_encoded_range','boundary_condition':'enforced_zero_state',
           'operator_is_exact_or_bounded':True,'input_amplitude_bound':'1',
           'quantization_abs_bound':'0','arithmetic_abs_bound':'0','model_mismatch_abs_bound':'0',
           'input_evidence_sha256':psha,'operator_evidence_sha256':bsha,'boundary_evidence_sha256':psha,
           'geometry_evidence_sha256':psha,'radius_derivation_sha256':bsha,
           'work_target':'raw_recorded_work','raw_work_distortion_bound':'1747/256','raw_work_bridge_sha256':bsha,
           'direct_same_information_comparator':True,
           'evidence_scope':'constructed exact rational control; not a real device'}
    mutations={
      'constructed_exact_control':{},
      'missing_input_bound':{'input_amplitude_bound':None},
      'historical_maximum_as_bound':{'input_envelope_basis':'past_record_maximum'},
      'unknown_boundary':{'boundary_condition':'assumed_steady_state'},
      'unknown_operator':{'operator_is_exact_or_bounded':None},
      'missing_quantization':{'quantization_abs_bound':None},
      'missing_arithmetic':{'arithmetic_abs_bound':None},
      'missing_model_mismatch':{'model_mismatch_abs_bound':None},
      'hidden_force_tuning':{'hidden_target_forces_used_for_radius':True},
      'unverified_physical_target':{'physical_work_claim':True},
      'missing_raw_work_bridge':{'raw_work_bridge_sha256':None},
      'unreviewed_input_evidence':{'input_evidence_sha256':'0'*64},
      'time_claim_without_mapping':{'phase_coordinate':'elapsed_seconds'},
      'missing_direct_comparator':{'direct_same_information_comparator':False},
      'unbounded_initial_state':{'boundary_condition':'independently_bounded_state','initial_state_bound':None},
    }
    results=[]
    for name,mutation in mutations.items():
        r=deepcopy(valid);r.update(mutation)
        out=gate(r,reviewed)
        expected='READY_FOR_RECORDED_NUMERICAL_CHECK' if name=='constructed_exact_control' else 'HOLD'
        assert out['status']==expected
        results.append({'case':name,'expected':expected,**out})
    (HERE/'outputs/GATE_CONTROLS.json').write_text(json.dumps({'controls':results,'count':len(results),
        'status':'PASS_STRUCTURAL_CONTROLS','warning':'The allow-list contains constructed controls only; no real calibration approved.'},indent=2)+'\n')
    (HERE/'CONSTRUCTED_RECEIPT_EXAMPLE.json').write_text(json.dumps(valid,indent=2)+'\n')
    empty=deepcopy(valid)
    for key in list(empty):
        if key not in ('target_kind','phase_coordinate','work_target','physical_work_claim'):
            empty[key]=None
    empty['evidence_scope']='Incomplete real-device template: MUST HOLD until reviewed evidence is supplied.'
    (HERE/'REAL_DEVICE_RECEIPT_TEMPLATE.json').write_text(json.dumps(empty,indent=2)+'\n')
    print(json.dumps({'status':'PASS_STRUCTURAL_CONTROLS','cases':len(results),'ready_constructed':1,'hold':len(results)-1}))

if __name__=='__main__':
    run_controls()
