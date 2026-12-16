// Shared live decision workspace used by Applications, Training, Rollout and IT infrastructure.
// Every page keeps its own header/extras; this markup supplies the dual landing cards,
// the View Existing list with a top-right Add button, the step wizard and the wide edit modal.
export const LIVE_PLAN_MARKUP = `
<sc-if value="{{planVisible}}" hint-placeholder-val="{{ false }}">
<header class="pg-head pg-bar">
<div style="flex:1 1 320px;display:flex;flex-direction:column;gap:4px">
<div class="pg-row"><span class="pg-icon"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="7" height="7"></rect><rect x="14" y="3" width="7" height="7"></rect><rect x="14" y="14" width="7" height="7"></rect><rect x="3" y="14" width="7" height="7"></rect></svg></span><h1 class="pg-title">{{planTitle}}</h1><span class="pg-tag">{{planTag}}</span></div>
<p class="pg-desc">{{planHeadingDesc}}</p>
</div>
<sc-if value="{{planShowBack}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn" onClick="{{planBack}}" style="border:1px solid #DCDFE4;background:#fff;color:#172B4D">← Back</button></sc-if>
<sc-if value="{{planIsList}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn primary" onClick="{{planAdd}}">+ {{planAddLabel}}</button></sc-if>
</header>

<sc-if value="{{planIsLanding}}" hint-placeholder-val="{{ false }}">
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:18px;max-width:1100px;align-items:stretch">
<button type="button" class="big" onClick="{{planViewExisting}}" style="border:1px solid #DCDFE4;display:flex;flex-direction:column;gap:12px;min-height:230px">
<span class="dc-tile" style="width:46px;height:46px;background:#E9F2FF;color:#0C66E4;font-size:14px">VIEW</span>
<span style="font-size:22px;font-weight:700">{{planViewLabel}}</span>
<span style="font-size:14px;color:#44546F;line-height:1.5">{{planViewDesc}}</span>
<span style="font-size:13px;color:#626F86;margin-top:auto">{{planCountLine}}</span>
</button>
<button type="button" class="big" onClick="{{planAdd}}" style="border:2px dashed #85B8FF;display:flex;flex-direction:column;gap:12px;min-height:230px">
<span class="dc-tile" style="width:46px;height:46px;background:#0C66E4;color:#fff;font-size:22px">+</span>
<span style="font-size:22px;font-weight:700">+ {{planAddLabel}}</span>
<span style="font-size:14px;color:#44546F;line-height:1.5">{{planAddDesc}}</span>
<span style="font-size:13px;color:#626F86;margin-top:auto">{{planAddMeta}}</span>
</button>
</div>
<sc-if value="{{planMsg}}" hint-placeholder-val="{{ false }}"><p role="status" style="margin:0;font-size:13px;color:#216E4E">{{planMsg}}</p></sc-if>
</sc-if>

<sc-if value="{{planIsList}}" hint-placeholder-val="{{ false }}">
<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;max-width:1240px">
<h2 style="margin:0;font-size:17px;font-weight:700">{{planViewLabel}}</h2>
<span style="font-size:12px;color:#5E6B81">{{planCountLine}}</span>
</div>
<sc-if value="{{planHasItems}}" hint-placeholder-val="{{ false }}">
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;align-items:stretch;max-width:1240px">
<sc-for list="{{planItems}}" as="it">
<button type="button" class="dc-card" onClick="{{it.open}}" style="font:inherit;text-align:left;cursor:pointer;color:#172B4D;border:1px solid #DCDFE4;border-left:4px solid {{it.color}};min-height:142px">
<div style="display:flex;justify-content:space-between;gap:8px;align-items:flex-start;width:100%"><span style="display:flex;gap:10px;align-items:center;min-width:0"><span class="dc-tile" style="background:{{it.tint}};color:{{it.color}}">{{it.code}}</span><span style="min-width:0"><span style="display:block;font-size:15px;font-weight:700">{{it.name}}</span><span style="display:block;font-size:11px;color:#5E6B81">{{it.meta}}</span></span></span><span class="dc-chip" style="background:{{it.statusBg}};color:{{it.statusFg}};white-space:nowrap">{{it.status}}</span></div>
<span style="display:block;font-size:12px;color:#44546F;line-height:1.45">{{it.summary}}</span>
<span style="display:block;font-size:11px;color:#5E6B81;margin-top:auto">{{it.footer}}</span>
</button>
</sc-for>
</div>
</sc-if>
<sc-if value="{{planNoItems}}" hint-placeholder-val="{{ false }}">
<div class="dc-card" style="max-width:760px;border-style:dashed;background:#F7F8FA;display:flex;flex-wrap:wrap;gap:12px;align-items:center"><span class="dc-tile" style="background:#E9F2FF;color:#0C66E4">0</span><p role="status" style="margin:0;font-size:14px;line-height:1.5;color:#172B4D;flex:1 1 300px">{{planEmptyText}}</p><button type="button" class="btn primary" onClick="{{planAdd}}">+ {{planAddLabel}}</button></div>
</sc-if>
<sc-if value="{{planMsg}}" hint-placeholder-val="{{ false }}"><p role="status" style="margin:0;font-size:13px;color:#216E4E">{{planMsg}}</p></sc-if>
</sc-if>

<sc-if value="{{planIsWizard}}" hint-placeholder-val="{{ false }}">
<ol aria-label="Steps" style="list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:6px">
<sc-for list="{{planSteps}}" as="s"><li><span class="dc-chip" style="background:{{s.bg}};color:{{s.fg}};font-size:12px;padding:5px 10px">{{s.label}}</span></li></sc-for>
</ol>
<section class="card" style="padding:20px;max-width:1100px;display:flex;flex-direction:column;gap:16px;box-sizing:border-box">
<div><h2 style="margin:0;font-size:18px;font-weight:700">{{planWizardTitle}}</h2><p style="margin:4px 0 0;font-size:13px;color:#44546F;line-height:1.5">{{planWizardIntro}}</p></div>
<sc-if value="{{planStepPick}}" hint-placeholder-val="{{ false }}">
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px">
<sc-for list="{{planOptions}}" as="o"><button type="button" onClick="{{o.pick}}" aria-pressed="{{o.pressed}}" style="font:inherit;text-align:left;cursor:pointer;color:#172B4D;border:{{o.border}};background:{{o.bg}};border-radius:7px;padding:12px;display:flex;flex-direction:column;gap:5px"><span style="display:flex;justify-content:space-between;gap:8px;align-items:center"><strong style="font-size:14px">{{o.name}}</strong><span class="dc-chip" style="background:{{o.statusBg}};color:{{o.statusFg}}">{{o.status}}</span></span><span style="font-size:12px;color:#5E6B81">{{o.meta}}</span><span style="font-size:12px;color:#44546F;line-height:1.4">{{o.detail}}</span></button></sc-for>
</div>
<sc-if value="{{planNoOptions}}" hint-placeholder-val="{{ false }}"><div style="border:1px dashed #C7CCD4;border-radius:7px;padding:14px;background:#F7F8FA;font-size:13px;color:#44546F">{{planNoOptionsText}}</div></sc-if>
</sc-if>
<sc-if value="{{planStepConfig}}" hint-placeholder-val="{{ false }}">
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Rollout approach
<select value="{{planDraft.rollout}}" onChange="{{planSetRollout}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:3px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planRolloutOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Cut-over
<select value="{{planDraft.cutover}}" onChange="{{planSetCutover}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:3px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planCutoverOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">People trained, percent
<input type="number" min="0" max="100" step="5" value="{{planDraft.train}}" onInput="{{planSetTrain}}" onChange="{{planSetTrain}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:3px;padding:0 8px;color:#172B4D"></label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Licences, percent
<input type="number" min="0" max="100" step="5" value="{{planDraft.licences}}" onInput="{{planSetLicences}}" onChange="{{planSetLicences}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:3px;padding:0 8px;color:#172B4D"></label>
</div>
<p style="margin:0;font-size:12px;color:#5E6B81;line-height:1.5">{{planDraftSummary}}</p>
</sc-if>
<sc-if value="{{planStepReview}}" hint-placeholder-val="{{ false }}">
<div style="border:1px solid #DCDFE4;border-radius:7px;padding:14px 16px;background:#F7F8FA;display:flex;flex-direction:column;gap:7px">
<sc-for list="{{planReview}}" as="r"><div style="display:flex;justify-content:space-between;gap:14px;font-size:13px"><span style="color:#5E6B81">{{r.k}}</span><strong style="text-align:right">{{r.v}}</strong></div></sc-for>
</div>
</sc-if>
<sc-if value="{{planError}}" hint-placeholder-val="{{ false }}"><p role="alert" style="margin:0;font-size:13px;color:#AE2E24">{{planError}}</p></sc-if>
<div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;border-top:1px solid #F1F2F4;padding-top:14px">
<sc-if value="{{planStepBack}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn" onClick="{{planWizardPrev}}" style="border:1px solid #DCDFE4;background:#fff;color:#172B4D">Previous</button></sc-if>
<sc-if value="{{planStepNext}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn primary" onClick="{{planWizardNext}}" style="opacity:{{planNextOpacity}}">{{planNextLabel}}</button></sc-if>
<sc-if value="{{planStepSave}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn primary" onClick="{{planWizardSave}}" style="opacity:{{planSaveOpacity}}">{{planSaveLabel}}</button></sc-if>
<sc-if value="{{planMsg}}" hint-placeholder-val="{{ false }}"><span style="font-size:13px;color:#216E4E">{{planMsg}}</span></sc-if>
</div>
</section>
</sc-if>

<sc-if value="{{planModalOpen}}" hint-placeholder-val="{{ false }}">
<div style="position:fixed;inset:0;background:rgba(9,30,66,.54);display:flex;align-items:center;justify-content:center;padding:20px;z-index:50">
<div role="dialog" aria-modal="true" aria-label="{{planModal.title}}" class="card" style="width:min(960px,96vw);max-height:90vh;overflow:auto;padding:24px;display:flex;flex-direction:column;gap:16px;box-sizing:border-box;background:#fff">
<div style="display:flex;justify-content:space-between;gap:12px;align-items:flex-start"><div><div style="font-size:12px;color:#5E6B81">{{planModal.meta}}</div><h2 style="margin:2px 0 0;font-size:22px;font-weight:700">{{planModal.title}}</h2></div><span class="dc-chip" style="background:{{planModal.statusBg}};color:{{planModal.statusFg}}">{{planModal.status}}</span></div>
<p style="margin:0;font-size:14px;color:#44546F;line-height:1.55">{{planModal.summary}}</p>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px">
<sc-for list="{{planModal.facts}}" as="f"><div style="border:1px solid #EBECF0;border-radius:6px;padding:10px 12px;background:#FAFBFC"><div style="font-size:11px;color:#5E6B81">{{f.k}}</div><div style="font-size:13px;font-weight:600;margin-top:2px;line-height:1.4">{{f.v}}</div></div></sc-for>
</div>
<sc-if value="{{planModal.editable}}" hint-placeholder-val="{{ false }}">
<div style="border-top:1px solid #DCDFE4;padding-top:14px;display:flex;flex-direction:column;gap:12px">
<h3 style="margin:0;font-size:15px;font-weight:700">Edit for the next round</h3>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Rollout approach
<select value="{{planModal.rollout}}" onChange="{{planModal.setRollout}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:3px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planRolloutOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Cut-over
<select value="{{planModal.cutover}}" onChange="{{planModal.setCutover}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:3px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planCutoverOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">People trained, percent
<input type="number" min="0" max="100" step="5" value="{{planModal.train}}" onInput="{{planModal.setTrain}}" onChange="{{planModal.setTrain}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:3px;padding:0 8px;color:#172B4D"></label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Licences, percent
<input type="number" min="0" max="100" step="5" value="{{planModal.licences}}" onInput="{{planModal.setLicences}}" onChange="{{planModal.setLicences}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:3px;padding:0 8px;color:#172B4D"></label>
</div>
<p style="margin:0;font-size:12px;color:#5E6B81;line-height:1.5">{{planModal.note}}</p>
</div>
</sc-if>
<sc-if value="{{planModal.message}}" hint-placeholder-val="{{ false }}"><p role="alert" style="margin:0;font-size:13px;color:#AE2E24">{{planModal.message}}</p></sc-if>
<div style="display:flex;gap:10px;flex-wrap:wrap;justify-content:flex-end;border-top:1px solid #DCDFE4;padding-top:14px">
<sc-if value="{{planModal.canRemove}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn" onClick="{{planModal.remove}}" style="border:1px solid #AE2E24;color:#AE2E24;background:#fff">{{planModal.removeLabel}}</button></sc-if>
<button type="button" class="btn" onClick="{{planModal.close}}" style="border:1px solid #C7CCD4;background:#fff;color:#172B4D">Close</button>
<sc-if value="{{planModal.canReplace}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn primary" onClick="{{planModal.replace}}">Plan a replacement</button></sc-if>
<sc-if value="{{planModal.editable}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn primary" onClick="{{planModal.save}}" style="opacity:{{planModal.saveOpacity}}">{{planModal.saveLabel}}</button></sc-if>
</div>
</div>
</div>
</sc-if>
</sc-if>
`;
