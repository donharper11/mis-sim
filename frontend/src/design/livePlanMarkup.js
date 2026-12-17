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
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px">
<div style="display:flex;flex-direction:column;gap:6px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Rollout approach
<select value="{{planDraft.rollout}}" onChange="{{planSetRollout}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planRolloutOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planRolloutHelp}}</div>
</div>
<sc-if value="{{planWizardShowCutover}}" hint-placeholder-val="{{ false }}">
<div style="display:flex;flex-direction:column;gap:6px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Cut-over
<select value="{{planDraft.cutover}}" onChange="{{planSetCutover}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planCutoverOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planCutoverHelp}}</div>
</div>
</sc-if>
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">People trained, percent
<input type="number" min="0" max="100" step="5" value="{{planDraft.train}}" onInput="{{planSetTrain}}" onChange="{{planSetTrain}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label>
<sc-if value="{{planWizardShowLicences}}" hint-placeholder-val="{{ false }}">
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Licences, percent
<input type="number" min="0" max="100" step="5" value="{{planDraft.licences}}" onInput="{{planSetLicences}}" onChange="{{planSetLicences}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label>
</sc-if>
</div>
<sc-if value="{{planWizardAddons}}" hint-placeholder-val="{{ false }}">
<div style="border-top:1px solid #EBECF0;padding-top:12px;display:flex;flex-direction:column;gap:10px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600;max-width:360px">Tier
<select value="{{planDraft.tier}}" onChange="{{planSetTier}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTierOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<div><div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81;margin-bottom:6px">Add-on levels</div><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px"><sc-for list="{{planDraftAddonRows}}" as="a"><div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#fff;display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">{{a.label}}</strong><span style="font-size:12px;color:#0055CC;font-weight:700;white-space:nowrap">{{a.levelLabel}} · {{a.value}}%</span></div><div style="font-size:12px;color:#44546F;line-height:1.45">{{a.bandDescription}}</div><input type="range" aria-label="{{a.label}}" min="{{a.min}}" max="{{a.max}}" step="{{a.step}}" value="{{a.value}}" onInput="{{a.set}}" onChange="{{a.set}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="display:flex;justify-content:space-between;gap:10px;font-size:11px;color:#5E6B81;line-height:1.4"><span>{{a.description}}</span><strong style="white-space:nowrap;color:#172B4D">{{a.costText}}</strong></div></div></sc-for></div></div>
<div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#F7F8FA;display:flex;flex-direction:column;gap:4px;font-size:12px;color:#44546F"><div>Add-ons at these levels: <strong style="color:#172B4D">{{planDraftAddonTotalsText}}</strong></div><div>This component (with tier and cut-over): <strong style="color:#172B4D">{{planDraftComponentCostText}}</strong></div><div>Whole round plan estimate: <strong style="color:#172B4D">{{planDraftPlanCostText}}</strong></div><div style="font-size:11px;color:#5E6B81">Figures update as sliders move; the budget check on save is authoritative.</div></div>
</div>
</sc-if>
<sc-if value="{{planWizardTraining}}" hint-placeholder-val="{{ false }}">
<div style="border-top:1px solid #EBECF0;padding-top:12px;display:flex;flex-direction:column;gap:12px">
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Training format<select value="{{planDraft.training_format}}" onChange="{{planSetTrainingFormat}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTrainingFormatOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Training provider<select value="{{planDraft.training_provider}}" onChange="{{planSetTrainingProvider}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTrainingProviderOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
</div>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px">
<div style="display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">Hours per person</strong><span style="font-size:12px;color:#0055CC;font-weight:700">{{planDraft.training_hours}} · {{planDraftHoursBandLabel}}</span></div><input type="range" aria-label="Hours per person" min="{{planTrainingHoursMin}}" max="{{planTrainingHoursMax}}" step="1" value="{{planDraft.training_hours}}" onInput="{{planSetTrainingHours}}" onChange="{{planSetTrainingHours}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planDraftHoursBandDescription}}</div></div>
<div style="display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">Hands-on practice, percent</strong><span style="font-size:12px;color:#0055CC;font-weight:700">{{planDraft.training_practice}} · {{planDraftPracticeBandLabel}}</span></div><input type="range" aria-label="Hands-on practice, percent" min="{{planTrainingPracticeMin}}" max="{{planTrainingPracticeMax}}" step="5" value="{{planDraft.training_practice}}" onInput="{{planSetTrainingPractice}}" onChange="{{planSetTrainingPractice}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planDraftPracticeBandDescription}}</div></div>
<div style="display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">Follow-up coaching, percent</strong><span style="font-size:12px;color:#0055CC;font-weight:700">{{planDraft.training_coach}} · {{planDraftCoachBandLabel}}</span></div><input type="range" aria-label="Follow-up coaching, percent" min="{{planTrainingCoachMin}}" max="{{planTrainingCoachMax}}" step="5" value="{{planDraft.training_coach}}" onInput="{{planSetTrainingCoach}}" onChange="{{planSetTrainingCoach}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planDraftCoachBandDescription}}</div></div>
</div>
<div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#F7F8FA;display:flex;flex-direction:column;gap:4px;font-size:12px;color:#44546F">
<div>Training cost at these settings: <strong style="color:#172B4D">{{planDraftTrainingCostText}}</strong></div>
<div>Whole round plan estimate: <strong style="color:#172B4D">{{planDraftPlanCostText}}</strong></div>
</div>
</div>
</sc-if>
<sc-if value="{{planWizardRollout}}" hint-placeholder-val="{{ false }}">
<div style="border-top:1px solid #EBECF0;padding-top:12px;display:flex;flex-direction:column;gap:10px">
<div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81">Complementary rollout assets</div>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px"><sc-for list="{{planDraftRolloutAssetRows}}" as="a"><div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#fff;display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">{{a.label}}</strong><span style="font-size:12px;color:#0055CC;font-weight:700;white-space:nowrap">{{a.levelLabel}} · {{a.value}}%</span></div><div style="font-size:12px;color:#44546F;line-height:1.45">{{a.bandDescription}}</div><input type="range" aria-label="{{a.label}}, percent" min="0" max="100" step="10" value="{{a.value}}" onInput="{{a.set}}" onChange="{{a.set}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="display:flex;justify-content:space-between;gap:10px;font-size:11px;color:#5E6B81;line-height:1.4"><span>{{a.description}}</span><strong style="white-space:nowrap;color:#172B4D">{{a.costText}}</strong></div></div></sc-for></div>
<div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#F7F8FA;display:flex;flex-direction:column;gap:4px;font-size:12px;color:#44546F"><div>Rollout assets: <strong style="color:#172B4D">{{planDraftAssetsCostText}}</strong></div><div>Whole round plan estimate: <strong style="color:#172B4D">{{planDraftPlanCostText}}</strong></div></div>
</div>
</sc-if>
<sc-if value="{{planWizardTrainingDefaults}}" hint-placeholder-val="{{ false }}"><div style="border:1px solid #EBECF0;border-radius:6px;padding:10px 12px;background:#F7F8FA;font-size:12px;color:#44546F;line-height:1.5">{{planWizardTrainingDefaults}}</div></sc-if>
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
<div style="position:fixed;inset:0;background:rgba(9,30,66,.58);display:flex;align-items:center;justify-content:center;padding:24px;z-index:60">
<div role="dialog" aria-modal="true" aria-label="{{planModal.title}}" class="card" style="width:min(1040px,96vw);max-height:92vh;overflow:hidden;display:flex;flex-direction:column;box-sizing:border-box;background:#fff;border-radius:10px;box-shadow:0 20px 56px rgba(9,30,66,.30);border-top:4px solid {{planModal.accent}}">
<header style="display:flex;justify-content:space-between;gap:16px;align-items:flex-start;padding:18px 24px 14px;border-bottom:1px solid #DCDFE4">
<div style="display:flex;gap:12px;align-items:flex-start;min-width:0">
<span class="dc-tile" style="width:42px;height:42px;background:{{planModal.tint}};color:{{planModal.accent}};font-size:11px">{{planModal.code}}</span>
<div style="min-width:0">
<div style="font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#5E6B81">{{planModal.eyebrow}}</div>
<h2 style="margin:2px 0 0;font-size:22px;font-weight:700;line-height:1.25;color:#172B4D">{{planModal.title}}</h2>
<div style="font-size:13px;color:#5E6B81;margin-top:2px">{{planModal.subtitle}}</div>
</div>
</div>
<div style="display:flex;align-items:center;gap:8px;flex:none">
<span class="dc-chip" style="background:{{planModal.statusBg}};color:{{planModal.statusFg}}">{{planModal.status}}</span>
<button type="button" aria-label="Dismiss dialog" onClick="{{planModal.close}}" style="font:inherit;border:1px solid #DCDFE4;background:#fff;color:#44546F;border-radius:4px;width:32px;height:32px;cursor:pointer;font-size:18px;line-height:1">×</button>
</div>
</header>
<div style="padding:18px 24px 20px;overflow:auto;display:flex;flex-direction:column;gap:16px">
<sc-if value="{{planModal.isInherited}}" hint-placeholder-val="{{ false }}">
<p style="margin:0;font-size:14px;color:#44546F;line-height:1.55">{{planModal.summary}}</p>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px">
<sc-for list="{{planModal.facts}}" as="f"><div style="border:1px solid #EBECF0;border-radius:7px;padding:11px 13px;background:#F7F8FA"><div style="font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81">{{f.k}}</div><div style="font-size:13px;font-weight:600;margin-top:3px;line-height:1.4;color:#172B4D">{{f.v}}</div></div></sc-for>
</div>
<div role="note" style="border-left:3px solid #85B8FF;background:#F1F7FF;border-radius:0 6px 6px 0;padding:10px 12px;font-size:12px;color:#44546F;line-height:1.55">{{planModal.note}}</div>
</sc-if>
<sc-if value="{{planModal.inheritedPlan}}" hint-placeholder-val="{{ false }}">
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:16px;display:flex;flex-direction:column;gap:14px;background:#FAFBFC">
<h3 style="margin:0;font-size:15px;font-weight:700">Plan a replacement or addition for the next round</h3>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F;max-width:520px">Replacement system
<select value="{{planModal.planOption}}" onChange="{{planModal.setPlanOption}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planModal.planOptions}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<sc-if value="{{planModal.inheritedPlanAddons}}" hint-placeholder-val="{{ false }}">
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;align-items:end">
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Tier<select value="{{planModal.tier}}" onChange="{{planModal.setTier}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTierOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<div style="font-size:11px;color:#5E6B81">Cost effect: {{planModal.tierCostText}}</div>
</div>
<div><div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81;margin-bottom:6px">Add-on levels</div><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px"><sc-for list="{{planModal.addonRows}}" as="a"><div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#fff;display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">{{a.label}}</strong><span style="font-size:12px;color:#0055CC;font-weight:700;white-space:nowrap">{{a.levelLabel}} · {{a.value}}%</span></div><div style="font-size:12px;color:#44546F;line-height:1.45">{{a.bandDescription}}</div><input type="range" aria-label="{{a.label}}" min="{{a.min}}" max="{{a.max}}" step="{{a.step}}" value="{{a.value}}" onInput="{{a.set}}" onChange="{{a.set}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="display:flex;justify-content:space-between;gap:10px;font-size:11px;color:#5E6B81;line-height:1.4"><span>{{a.description}}</span><strong style="white-space:nowrap;color:#172B4D">{{a.costText}}</strong></div></div></sc-for></div></div>
</sc-if>
<sc-if value="{{planModal.inheritedPlanTraining}}" hint-placeholder-val="{{ false }}">
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Training format<select value="{{planModal.training_format}}" onChange="{{planModal.setTrainingFormat}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTrainingFormatOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Training provider<select value="{{planModal.training_provider}}" onChange="{{planModal.setTrainingProvider}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTrainingProviderOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
</div>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px">
<div style="display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">Hours per person</strong><span style="font-size:12px;color:#0055CC;font-weight:700">{{planModal.training_hours}} · {{planModal.hoursBandLabel}}</span></div><input type="range" aria-label="Hours per person" min="{{planModal.trainingHoursMin}}" max="{{planModal.trainingHoursMax}}" step="1" value="{{planModal.training_hours}}" onInput="{{planModal.setTrainingHours}}" onChange="{{planModal.setTrainingHours}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planModal.hoursBandDescription}}</div></div>
<div style="display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">Hands-on practice, percent</strong><span style="font-size:12px;color:#0055CC;font-weight:700">{{planModal.training_practice}} · {{planModal.practiceBandLabel}}</span></div><input type="range" aria-label="Hands-on practice, percent" min="{{planModal.trainingPracticeMin}}" max="{{planModal.trainingPracticeMax}}" step="5" value="{{planModal.training_practice}}" onInput="{{planModal.setTrainingPractice}}" onChange="{{planModal.setTrainingPractice}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planModal.practiceBandDescription}}</div></div>
<div style="display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">Follow-up coaching, percent</strong><span style="font-size:12px;color:#0055CC;font-weight:700">{{planModal.training_coach}} · {{planModal.coachBandLabel}}</span></div><input type="range" aria-label="Follow-up coaching, percent" min="{{planModal.trainingCoachMin}}" max="{{planModal.trainingCoachMax}}" step="5" value="{{planModal.training_coach}}" onInput="{{planModal.setTrainingCoach}}" onChange="{{planModal.setTrainingCoach}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planModal.coachBandDescription}}</div></div>
</div>
</sc-if>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Rollout approach<select value="{{planModal.rollout}}" onChange="{{planModal.setRollout}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planRolloutOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<sc-if value="{{planModal.inheritedPlanShowDelivery}}" hint-placeholder-val="{{ false }}">
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Cut-over<select value="{{planModal.cutover}}" onChange="{{planModal.setCutover}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planCutoverOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
</sc-if>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">People trained, percent<input type="number" min="0" max="100" step="5" value="{{planModal.train}}" onInput="{{planModal.setTrain}}" onChange="{{planModal.setTrain}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label>
<sc-if value="{{planModal.inheritedPlanShowDelivery}}" hint-placeholder-val="{{ false }}">
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Licences, percent<input type="number" min="0" max="100" step="5" value="{{planModal.licences}}" onInput="{{planModal.setLicences}}" onChange="{{planModal.setLicences}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label>
</sc-if>
</div>
<sc-if value="{{planModal.inheritedPlanTraining}}" hint-placeholder-val="{{ false }}"><div style="font-size:12px;color:#5E6B81">System plan defaults: cut-over {{planModal.cutoverLabel}}, {{planModal.licenceText}}.</div></sc-if>
<div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#F7F8FA;display:flex;flex-direction:column;gap:4px;font-size:12px;color:#44546F"><div>Add-ons at these levels: <strong style="color:#172B4D">{{planModal.addonTotalsText}}</strong></div><div>This component (with tier and cut-over): <strong style="color:#172B4D">{{planModal.componentCostText}}</strong></div><div>Whole round plan estimate: <strong style="color:#172B4D">{{planModal.planCostText}}</strong></div><div style="font-size:11px;color:#5E6B81">Figures update as sliders move; the budget check on save is authoritative.</div></div>
</section>
</sc-if>
<sc-if value="{{planModal.hasProduct}}" hint-placeholder-val="{{ false }}">
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px">
<sc-for list="{{planModal.metrics}}" as="m"><div style="border:1px solid #EBECF0;border-radius:7px;padding:10px 12px;background:#F7F8FA"><div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81">{{m.k}}</div><div style="font-size:14px;font-weight:700;color:#172B4D;margin-top:3px;line-height:1.35">{{m.v}}</div></div></sc-for>
</div>
<div style="display:grid;grid-template-columns:minmax(0,2fr) minmax(250px,1fr);gap:18px;align-items:start">
<div style="display:flex;flex-direction:column;gap:14px;min-width:0">

<sc-if value="{{planModal.isApplications}}" hint-placeholder-val="{{ false }}">
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:10px">
<h3 style="margin:0;font-size:14px;font-weight:700">Business fit</h3>
<sc-if value="{{planModal.what}}" hint-placeholder-val="{{ false }}"><p style="margin:0;font-size:13px;color:#44546F;line-height:1.5">{{planModal.what}}</p></sc-if>
<sc-if value="{{planModal.hasUnits}}" hint-placeholder-val="{{ false }}"><div><div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81;margin-bottom:5px">Units served</div><div style="display:flex;flex-wrap:wrap;gap:6px"><sc-for list="{{planModal.units}}" as="u"><span class="dc-chip" style="background:#E9F2FF;color:#0055CC">{{u}}</span></sc-for></div></div></sc-if>
<sc-if value="{{planModal.hasCaps}}" hint-placeholder-val="{{ false }}"><div><div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81;margin-bottom:6px">Capabilities delivered</div><div style="display:flex;flex-direction:column;gap:6px"><sc-for list="{{planModal.caps}}" as="c"><div style="display:grid;grid-template-columns:minmax(0,1fr) 120px 40px;gap:8px;align-items:center;font-size:12px"><span>{{c.label}}</span><span class="dc-meter" style="margin:0"><span style="width:{{c.pct}}%;background:#0C66E4"></span></span><strong style="text-align:right">{{c.levelText}}</strong></div></sc-for></div></div></sc-if>
<p style="margin:0;font-size:12px;color:#5E6B81">{{planModal.fitText}} · Delivery risk: {{planModal.risk}}</p>
</section>
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:10px">
<h3 style="margin:0;font-size:14px;font-weight:700">Commercials and timing</h3>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px">
<div><div style="font-size:11px;color:#5E6B81">Upfront</div><strong style="font-size:14px">{{planModal.capexText}}</strong></div>
<div><div style="font-size:11px;color:#5E6B81">Per round from go-live</div><strong style="font-size:14px">{{planModal.perText}}</strong></div>
<div><div style="font-size:11px;color:#5E6B81">Ready in</div><strong style="font-size:14px">{{planModal.readyText}}</strong></div>
</div>
<sc-if value="{{planModal.slipText}}" hint-placeholder-val="{{ false }}"><div role="note" style="font-size:12px;color:#A54800;background:#FFF3EB;border-radius:5px;padding:8px 10px;line-height:1.45">{{planModal.slipText}}</div></sc-if>
<sc-if value="{{planModal.adoptionText}}" hint-placeholder-val="{{ false }}"><div style="font-size:12px;color:#216E4E">{{planModal.adoptionText}}</div></sc-if>
</section>
<sc-if value="{{planModal.editable}}" hint-placeholder-val="{{ false }}">
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:12px;background:#FAFBFC">
<h3 style="margin:0;font-size:14px;font-weight:700">Tier and add-ons</h3>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F;max-width:340px">Tier<select value="{{planModal.tier}}" onChange="{{planModal.setTier}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTierOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<div style="font-size:11px;color:#5E6B81">Cost effect: {{planModal.tierCostText}}</div>
<div><div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81;margin-bottom:6px">Add-on levels</div><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px"><sc-for list="{{planModal.addonRows}}" as="a"><div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#fff;display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">{{a.label}}</strong><span style="font-size:12px;color:#0055CC;font-weight:700;white-space:nowrap">{{a.levelLabel}} · {{a.value}}%</span></div><div style="font-size:12px;color:#44546F;line-height:1.45">{{a.bandDescription}}</div><input type="range" aria-label="{{a.label}}" min="{{a.min}}" max="{{a.max}}" step="{{a.step}}" value="{{a.value}}" onInput="{{a.set}}" onChange="{{a.set}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="display:flex;justify-content:space-between;gap:10px;font-size:11px;color:#5E6B81;line-height:1.4"><span>{{a.description}}</span><strong style="white-space:nowrap;color:#172B4D">{{a.costText}}</strong></div></div></sc-for></div></div>
<div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#F7F8FA;display:flex;flex-direction:column;gap:4px;font-size:12px;color:#44546F"><div>Add-ons at these levels: <strong style="color:#172B4D">{{planModal.addonTotalsText}}</strong></div><div>This component (with tier and cut-over): <strong style="color:#172B4D">{{planModal.componentCostText}}</strong></div><div>Whole round plan estimate: <strong style="color:#172B4D">{{planModal.planCostText}}</strong></div><div style="font-size:11px;color:#5E6B81">Figures update as sliders move; the budget check on save is authoritative.</div></div>
</section>
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:12px;background:#FAFBFC">
<h3 style="margin:0;font-size:14px;font-weight:700">Delivery plan for this round</h3>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px">
<div style="display:flex;flex-direction:column;gap:5px"><label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Rollout approach<select value="{{planModal.rollout}}" onChange="{{planModal.setRollout}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planRolloutOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label><div style="font-size:11px;color:#5E6B81;line-height:1.4">{{planModal.rolloutHelp}}</div></div>
<div style="display:flex;flex-direction:column;gap:5px"><label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Cut-over<select value="{{planModal.cutover}}" onChange="{{planModal.setCutover}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planCutoverOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label><div style="font-size:11px;color:#5E6B81;line-height:1.4">{{planModal.cutoverHelp}}</div></div>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">People trained, percent<input type="number" min="0" max="100" step="5" value="{{planModal.train}}" onInput="{{planModal.setTrain}}" onChange="{{planModal.setTrain}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Licences, percent<input type="number" min="0" max="100" step="5" value="{{planModal.licences}}" onInput="{{planModal.setLicences}}" onChange="{{planModal.setLicences}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label>
</div>
</section>
</sc-if>
</sc-if>

<sc-if value="{{planModal.isInfrastructure}}" hint-placeholder-val="{{ false }}">
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:10px">
<h3 style="margin:0;font-size:14px;font-weight:700">Infrastructure profile</h3>
<div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;border:1px solid #EBECF0;border-radius:6px;padding:10px 12px;background:#F7F8FA"><div><div style="font-size:11px;color:#5E6B81">Current platform</div><strong style="font-size:14px">{{planModal.platformLabel}}</strong><div style="font-size:12px;color:#5E6B81;margin-top:2px">{{planModal.platformNote}}</div></div><div><div style="font-size:11px;color:#5E6B81">Sourcing</div><strong style="font-size:14px">{{planModal.kindLabel}}</strong></div></div>
<sc-if value="{{planModal.hasUnits}}" hint-placeholder-val="{{ false }}"><div><div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81;margin-bottom:5px">Units served</div><div style="display:flex;flex-wrap:wrap;gap:6px"><sc-for list="{{planModal.units}}" as="u"><span class="dc-chip" style="background:#E9F2FF;color:#0055CC">{{u}}</span></sc-for></div></div></sc-if>
<sc-if value="{{planModal.hasCaps}}" hint-placeholder-val="{{ false }}"><div><div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81;margin-bottom:6px">Platform capabilities</div><div style="display:flex;flex-direction:column;gap:6px"><sc-for list="{{planModal.caps}}" as="c"><div style="display:grid;grid-template-columns:minmax(0,1fr) 120px 40px;gap:8px;align-items:center;font-size:12px"><span>{{c.label}}</span><span class="dc-meter" style="margin:0"><span style="width:{{c.pct}}%;background:#0C66E4"></span></span><strong style="text-align:right">{{c.levelText}}</strong></div></sc-for></div></div></sc-if>
<p style="margin:0;font-size:12px;color:#5E6B81">{{planModal.fitText}} · Delivery risk: {{planModal.risk}}</p>
</section>
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:10px">
<h3 style="margin:0;font-size:14px;font-weight:700">Commercials and capacity</h3>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px">
<div><div style="font-size:11px;color:#5E6B81">Upfront</div><strong style="font-size:14px">{{planModal.capexText}}</strong></div>
<div><div style="font-size:11px;color:#5E6B81">Per round from go-live</div><strong style="font-size:14px">{{planModal.perText}}</strong></div>
<div><div style="font-size:11px;color:#5E6B81">Lead time</div><strong style="font-size:14px">{{planModal.readyText}}</strong></div>
</div>
<sc-if value="{{planModal.slipText}}" hint-placeholder-val="{{ false }}"><div role="note" style="font-size:12px;color:#A54800;background:#FFF3EB;border-radius:5px;padding:8px 10px;line-height:1.45">{{planModal.slipText}}</div></sc-if>
<sc-if value="{{planModal.adoptionText}}" hint-placeholder-val="{{ false }}"><div style="font-size:12px;color:#216E4E">{{planModal.adoptionText}}</div></sc-if>
</section>
<sc-if value="{{planModal.editable}}" hint-placeholder-val="{{ false }}">
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:12px;background:#FAFBFC">
<h3 style="margin:0;font-size:14px;font-weight:700">Tier and add-ons</h3>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F;max-width:340px">Tier<select value="{{planModal.tier}}" onChange="{{planModal.setTier}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTierOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<div style="font-size:11px;color:#5E6B81">Cost effect: {{planModal.tierCostText}}</div>
<div><div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81;margin-bottom:6px">Add-on levels</div><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px"><sc-for list="{{planModal.addonRows}}" as="a"><div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#fff;display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">{{a.label}}</strong><span style="font-size:12px;color:#0055CC;font-weight:700;white-space:nowrap">{{a.levelLabel}} · {{a.value}}%</span></div><div style="font-size:12px;color:#44546F;line-height:1.45">{{a.bandDescription}}</div><input type="range" aria-label="{{a.label}}" min="{{a.min}}" max="{{a.max}}" step="{{a.step}}" value="{{a.value}}" onInput="{{a.set}}" onChange="{{a.set}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="display:flex;justify-content:space-between;gap:10px;font-size:11px;color:#5E6B81;line-height:1.4"><span>{{a.description}}</span><strong style="white-space:nowrap;color:#172B4D">{{a.costText}}</strong></div></div></sc-for></div></div>
<div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#F7F8FA;display:flex;flex-direction:column;gap:4px;font-size:12px;color:#44546F"><div>Add-ons at these levels: <strong style="color:#172B4D">{{planModal.addonTotalsText}}</strong></div><div>This component (with tier and cut-over): <strong style="color:#172B4D">{{planModal.componentCostText}}</strong></div><div>Whole round plan estimate: <strong style="color:#172B4D">{{planModal.planCostText}}</strong></div><div style="font-size:11px;color:#5E6B81">Figures update as sliders move; the budget check on save is authoritative.</div></div>
</section>
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:12px;background:#FAFBFC">
<h3 style="margin:0;font-size:14px;font-weight:700">Deployment plan for this round</h3>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px">
<div style="display:flex;flex-direction:column;gap:5px"><label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Rollout approach<select value="{{planModal.rollout}}" onChange="{{planModal.setRollout}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planRolloutOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label><div style="font-size:11px;color:#5E6B81;line-height:1.4">{{planModal.rolloutHelp}}</div></div>
<div style="display:flex;flex-direction:column;gap:5px"><label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Cut-over<select value="{{planModal.cutover}}" onChange="{{planModal.setCutover}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planCutoverOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label><div style="font-size:11px;color:#5E6B81;line-height:1.4">{{planModal.cutoverHelp}}</div></div>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">People trained, percent<input type="number" min="0" max="100" step="5" value="{{planModal.train}}" onInput="{{planModal.setTrain}}" onChange="{{planModal.setTrain}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Licences, percent<input type="number" min="0" max="100" step="5" value="{{planModal.licences}}" onInput="{{planModal.setLicences}}" onChange="{{planModal.setLicences}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label>
</div>
</section>
</sc-if>
</sc-if>

<sc-if value="{{planModal.isRollout}}" hint-placeholder-val="{{ false }}">
<sc-if value="{{planModal.editable}}" hint-placeholder-val="{{ false }}">
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:14px;background:#FAFBFC">
<h3 style="margin:0;font-size:14px;font-weight:700">Rollout plan for this round</h3>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px">
<div style="display:flex;flex-direction:column;gap:5px"><label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Rollout approach<select value="{{planModal.rollout}}" onChange="{{planModal.setRollout}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planRolloutOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label><div style="font-size:11px;color:#5E6B81;line-height:1.4">{{planModal.rolloutHelp}}</div></div>
<div style="display:flex;flex-direction:column;gap:5px"><label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Cut-over<select value="{{planModal.cutover}}" onChange="{{planModal.setCutover}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planCutoverOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label><div style="font-size:11px;color:#5E6B81;line-height:1.4">{{planModal.cutoverHelp}}</div></div>
<div style="display:flex;flex-direction:column;gap:5px"><label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">People trained, percent<input type="number" min="0" max="100" step="5" value="{{planModal.train}}" onInput="{{planModal.setTrain}}" onChange="{{planModal.setTrain}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label><div style="font-size:11px;color:#5E6B81;line-height:1.4">Share of the unit's people trained before go-live.</div></div>
<div style="display:flex;flex-direction:column;gap:5px"><label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Licences, percent<input type="number" min="0" max="100" step="5" value="{{planModal.licences}}" onInput="{{planModal.setLicences}}" onChange="{{planModal.setLicences}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label><div style="font-size:11px;color:#5E6B81;line-height:1.4">Share of the unit's people licensed to use it.</div></div>
</div>
</section>
</sc-if>
<sc-if value="{{planModal.isOwned}}" hint-placeholder-val="{{ false }}">
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:8px">
<h3 style="margin:0;font-size:14px;font-weight:700">Rollout record</h3>
<sc-for list="{{planModal.planRows}}" as="r"><div style="display:flex;justify-content:space-between;gap:12px;font-size:13px"><span style="color:#5E6B81">{{r.k}}</span><strong>{{r.v}}</strong></div></sc-for>
</section>
</sc-if>
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:12px;background:#FAFBFC">
<h3 style="margin:0;font-size:14px;font-weight:700">Complementary rollout assets</h3>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:10px"><sc-for list="{{planModal.rolloutAssetRows}}" as="a"><div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#fff;display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">{{a.label}}</strong><span style="font-size:12px;color:#0055CC;font-weight:700;white-space:nowrap">{{a.levelLabel}} · {{a.value}}%</span></div><div style="font-size:12px;color:#44546F;line-height:1.45">{{a.bandDescription}}</div><input type="range" aria-label="{{a.label}}, percent" min="0" max="100" step="10" value="{{a.value}}" onInput="{{a.set}}" onChange="{{a.set}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="display:flex;justify-content:space-between;gap:10px;font-size:11px;color:#5E6B81;line-height:1.4"><span>{{a.description}}</span><strong style="white-space:nowrap;color:#172B4D">{{a.costText}}</strong></div></div></sc-for></div>
<div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#F7F8FA;display:flex;flex-direction:column;gap:4px;font-size:12px;color:#44546F"><div>Rollout assets: <strong style="color:#172B4D">{{planModal.assetsCostText}}</strong></div><div>Whole round plan estimate: <strong style="color:#172B4D">{{planModal.planCostText}}</strong></div></div>
</section>
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:10px">
<h3 style="margin:0;font-size:14px;font-weight:700">System context</h3>
<sc-if value="{{planModal.what}}" hint-placeholder-val="{{ false }}"><p style="margin:0;font-size:13px;color:#44546F;line-height:1.5">{{planModal.what}}</p></sc-if>
<sc-if value="{{planModal.hasUnits}}" hint-placeholder-val="{{ false }}"><div><div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81;margin-bottom:5px">Units served</div><div style="display:flex;flex-wrap:wrap;gap:6px"><sc-for list="{{planModal.units}}" as="u"><span class="dc-chip" style="background:#E9F2FF;color:#0055CC">{{u}}</span></sc-for></div></div></sc-if>
<sc-if value="{{planModal.hasCaps}}" hint-placeholder-val="{{ false }}"><div style="display:flex;flex-direction:column;gap:6px"><sc-for list="{{planModal.caps}}" as="c"><div style="display:grid;grid-template-columns:minmax(0,1fr) 120px 40px;gap:8px;align-items:center;font-size:12px"><span>{{c.label}}</span><span class="dc-meter" style="margin:0"><span style="width:{{c.pct}}%;background:#0C66E4"></span></span><strong style="text-align:right">{{c.levelText}}</strong></div></sc-for></div></sc-if>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;font-size:12px"><div><span style="color:#5E6B81">Upfront</span><br><strong>{{planModal.capexText}}</strong></div><div><span style="color:#5E6B81">Per round</span><br><strong>{{planModal.perText}}</strong></div><div><span style="color:#5E6B81">Lead time</span><br><strong>{{planModal.readyText}}</strong></div></div>
<sc-if value="{{planModal.slipText}}" hint-placeholder-val="{{ false }}"><div role="note" style="font-size:12px;color:#A54800;background:#FFF3EB;border-radius:5px;padding:8px 10px;line-height:1.45">{{planModal.slipText}}</div></sc-if>
<sc-if value="{{planModal.adoptionText}}" hint-placeholder-val="{{ false }}"><div style="font-size:12px;color:#216E4E">{{planModal.adoptionText}}</div></sc-if>
</section>
</sc-if>

<sc-if value="{{planModal.isTraining}}" hint-placeholder-val="{{ false }}">
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:10px">
<h3 style="margin:0;font-size:14px;font-weight:700">Program scope</h3>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px"><div><div style="font-size:11px;color:#5E6B81">Covers system</div><strong style="font-size:14px">{{planModal.productName}}</strong></div><div><div style="font-size:11px;color:#5E6B81">Category</div><strong style="font-size:14px">{{planModal.cat}}</strong></div><div><div style="font-size:11px;color:#5E6B81">Sourcing</div><strong style="font-size:14px">{{planModal.kindLabel}}</strong></div></div>
<sc-if value="{{planModal.hasUnits}}" hint-placeholder-val="{{ false }}"><div><div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81;margin-bottom:5px">Audience: units served by the system</div><div style="display:flex;flex-wrap:wrap;gap:6px"><sc-for list="{{planModal.units}}" as="u"><span class="dc-chip" style="background:#E9F2FF;color:#0055CC">{{u}}</span></sc-for></div></div></sc-if>
</section>
<sc-if value="{{planModal.editable}}" hint-placeholder-val="{{ false }}">
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:12px;background:#FAFBFC">
<h3 style="margin:0;font-size:14px;font-weight:700">Training plan for this round</h3>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px">
<div style="display:flex;flex-direction:column;gap:5px"><label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Rollout approach<select value="{{planModal.rollout}}" onChange="{{planModal.setRollout}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planRolloutOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label><div style="font-size:11px;color:#5E6B81;line-height:1.4">Training cost: {{planModal.rolloutHelp}}</div></div>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">People trained, percent<input type="number" min="0" max="100" step="5" value="{{planModal.train}}" onInput="{{planModal.setTrain}}" onChange="{{planModal.setTrain}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label>
</div>
<div style="border-top:1px solid #EBECF0;padding-top:12px;display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Training format<select value="{{planModal.training_format}}" onChange="{{planModal.setTrainingFormat}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTrainingFormatOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Training provider<select value="{{planModal.training_provider}}" onChange="{{planModal.setTrainingProvider}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTrainingProviderOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
</div>
<div style="border-top:1px solid #EBECF0;padding-top:12px;display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px">
<div style="display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">Hours per person</strong><span style="font-size:12px;color:#0055CC;font-weight:700">{{planModal.training_hours}} · {{planModal.hoursBandLabel}}</span></div><input type="range" aria-label="Hours per person" min="{{planModal.trainingHoursMin}}" max="{{planModal.trainingHoursMax}}" step="1" value="{{planModal.training_hours}}" onInput="{{planModal.setTrainingHours}}" onChange="{{planModal.setTrainingHours}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planModal.hoursBandDescription}}</div></div>
<div style="display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">Hands-on practice, percent</strong><span style="font-size:12px;color:#0055CC;font-weight:700">{{planModal.training_practice}} · {{planModal.practiceBandLabel}}</span></div><input type="range" aria-label="Hands-on practice, percent" min="{{planModal.trainingPracticeMin}}" max="{{planModal.trainingPracticeMax}}" step="5" value="{{planModal.training_practice}}" onInput="{{planModal.setTrainingPractice}}" onChange="{{planModal.setTrainingPractice}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planModal.practiceBandDescription}}</div></div>
<div style="display:flex;flex-direction:column;gap:5px"><div style="display:flex;justify-content:space-between;gap:12px;align-items:baseline"><strong style="font-size:13px;color:#172B4D">Follow-up coaching, percent</strong><span style="font-size:12px;color:#0055CC;font-weight:700">{{planModal.training_coach}} · {{planModal.coachBandLabel}}</span></div><input type="range" aria-label="Follow-up coaching, percent" min="{{planModal.trainingCoachMin}}" max="{{planModal.trainingCoachMax}}" step="5" value="{{planModal.training_coach}}" onInput="{{planModal.setTrainingCoach}}" onChange="{{planModal.setTrainingCoach}}" style="width:100%;accent-color:#0C66E4;cursor:pointer"><div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planModal.coachBandDescription}}</div></div>
</div>
<div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#F7F8FA;display:flex;flex-direction:column;gap:4px;font-size:12px;color:#44546F"><div>Training cost at these settings: <strong style="color:#172B4D">{{planModal.trainingCostText}}</strong></div><div>Whole round plan estimate: <strong style="color:#172B4D">{{planModal.planCostText}}</strong></div></div>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;border-top:1px solid #EBECF0;padding-top:10px"><div><div style="font-size:11px;color:#5E6B81">System cut-over</div><strong style="font-size:13px">{{planModal.cutoverLabel}}</strong></div><div><div style="font-size:11px;color:#5E6B81">System licences</div><strong style="font-size:13px">{{planModal.licenceText}}</strong></div></div>
<div style="font-size:11px;color:#5E6B81;line-height:1.45">System cut-over and licences are set on the system's plan and stay unchanged here.</div>
</section>
</sc-if>
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:10px">
<h3 style="margin:0;font-size:14px;font-weight:700">Workforce context</h3>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px"><div><div style="font-size:11px;color:#5E6B81">People</div><strong style="font-size:15px">{{planModal.workforcePeople}}</strong></div><div><div style="font-size:11px;color:#5E6B81">System users</div><strong style="font-size:15px">{{planModal.workforceUsers}}</strong></div><div><div style="font-size:11px;color:#5E6B81">Formal training coverage</div><strong style="font-size:15px">{{planModal.workforceTrained}}</strong></div></div>
<div style="font-size:12px;color:#5E6B81;line-height:1.5">{{planModal.workforceNote}}</div>
</section>
</sc-if>

</div>
<aside style="border:1px solid #DCDFE4;border-radius:8px;background:#FAFBFC;padding:14px 16px;display:flex;flex-direction:column;gap:9px">
<h3 style="margin:0;font-size:14px;font-weight:700">Decision record</h3>
<sc-for list="{{planModal.atGlance}}" as="a"><div style="display:flex;justify-content:space-between;gap:12px;font-size:12px;line-height:1.4"><span style="color:#5E6B81">{{a.k}}</span><strong style="text-align:right;color:#172B4D">{{a.v}}</strong></div></sc-for>
<div style="border-top:1px solid #EBECF0;padding-top:9px;font-size:12px;color:#5E6B81;line-height:1.5">{{planModal.note}}</div>
</aside>
</div>
</sc-if>
<sc-if value="{{planModal.message}}" hint-placeholder-val="{{ false }}"><p role="alert" style="margin:0;font-size:13px;color:#AE2E24">{{planModal.message}}</p></sc-if>
</div>
<footer style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;padding:13px 24px;border-top:1px solid #DCDFE4;background:#FAFBFC">
<sc-if value="{{planModal.canRemove}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn" onClick="{{planModal.remove}}" style="border:1px solid #AE2E24;color:#AE2E24;background:#fff">{{planModal.removeLabel}}</button></sc-if>
<span style="flex:1 1 auto"></span>
<button type="button" class="btn" onClick="{{planModal.close}}" style="border:1px solid #C7CCD4;background:#fff;color:#172B4D">Close</button>
<sc-if value="{{planModal.canReplace}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn primary" onClick="{{planModal.replace}}">Plan a replacement</button></sc-if>
<sc-if value="{{planModal.inheritedPlan}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn primary" onClick="{{planModal.saveReplacement}}" style="opacity:{{planModal.saveReplacementOpacity}}">{{planModal.saveReplacementLabel}}</button></sc-if>
<sc-if value="{{planModal.editable}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn primary" onClick="{{planModal.save}}" style="opacity:{{planModal.saveOpacity}}">{{planModal.saveLabel}}</button></sc-if>
</footer>
</div>
</div>
</sc-if>
</sc-if>
`;
