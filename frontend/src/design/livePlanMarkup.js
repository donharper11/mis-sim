// Shared live decision workspace used by Applications, Training, Rollout and IT infrastructure.
// Every page keeps its own header/extras; this markup supplies the dual landing cards,
// the View Existing list with a top-right Add button, the step wizard and the wide edit modal.
export const LIVE_PLAN_MARKUP = `
<sc-if value="{{planVisible}}" hint-placeholder-val="{{ false }}">
<header class="pg-head pg-bar">
<div style="flex:1 1 320px;display:flex;flex-direction:column;gap:4px">
<div class="pg-row"><span class="pg-icon"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="7" height="7"></rect><rect x="14" y="3" width="7" height="7"></rect><rect x="14" y="14" width="7" height="7"></rect><rect x="3" y="14" width="7" height="7"></rect></svg></span><h1 class="pg-title">{{planTitle}}</h1><span class="pg-tag">{{planTag}}</span></div>
<p class="pg-desc">{{planHeadingDesc}}</p>
<sc-if value="{{planCostNote}}" hint-placeholder-val="{{ false }}"><p style="margin:3px 0 0;font-size:13px;color:#5B6B82;line-height:1.5">{{planCostNote}}</p></sc-if>
</div>
<sc-if value="{{hasInvoices}}"><button type="button" class="btn" onClick="{{showInvoices}}" style="border:1px solid #85B8FF;background:#E9F2FF;color:#0052CC">Invoice operations</button></sc-if>
<sc-if value="{{planShowBack}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn" onClick="{{planBack}}" style="border:1px solid #DCDFE4;background:#fff;color:#172B4D">← Back</button></sc-if>
<sc-if value="{{planIsList}}" hint-placeholder-val="{{ false }}"><sc-if value="{{planShowAdd}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn primary" onClick="{{planAdd}}">+ {{planAddLabel}}</button></sc-if></sc-if>
</header>

<sc-if value="{{planShowProgramsLine}}" hint-placeholder-val="{{ false }}">
<div class="dc-card" style="max-width:1240px;border-left:4px solid #0C66E4;display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;padding:10px 14px;box-sizing:border-box">
<strong style="font-size:13px;color:#172B4D">IT Powerhouse modifiers</strong>
<span style="font-size:13px;color:#44546F;line-height:1.45">{{planProgramsLine}}</span>
</div>
</sc-if>

<sc-if value="{{planIsLanding}}" hint-placeholder-val="{{ false }}">
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:18px;max-width:1100px;align-items:stretch">
<button type="button" class="big" onClick="{{planViewExisting}}" style="border:1px solid #DCDFE4;display:flex;flex-direction:column;gap:12px;min-height:230px">
<span class="dc-tile" style="width:46px;height:46px;background:#E9F2FF;color:#0C66E4;font-size:14px">VIEW</span>
<span style="font-size:22px;font-weight:700">{{planViewLabel}}</span>
<span style="font-size:14px;color:#44546F;line-height:1.5">{{planViewDesc}}</span>
<span style="font-size:13px;color:#626F86;margin-top:auto">{{planCountLine}}</span>
</button>
<sc-if value="{{planShowAdd}}" hint-placeholder-val="{{ false }}">
<button type="button" class="big" onClick="{{planAdd}}" style="border:2px dashed #85B8FF;display:flex;flex-direction:column;gap:12px;min-height:230px">
<span class="dc-tile" style="width:46px;height:46px;background:#0C66E4;color:#fff;font-size:22px">+</span>
<span style="font-size:22px;font-weight:700">+ {{planAddLabel}}</span>
<span style="font-size:14px;color:#44546F;line-height:1.5">{{planAddDesc}}</span>
<span style="font-size:13px;color:#626F86;margin-top:auto">{{planAddMeta}}</span>
</button>
</sc-if>
</div>
<sc-if value="{{planMsg}}" hint-placeholder-val="{{ false }}"><p role="status" style="margin:0;font-size:13px;color:#216E4E">{{planMsg}}</p></sc-if>
</sc-if>

<sc-if value="{{planIsList}}" hint-placeholder-val="{{ false }}">
<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;max-width:1240px">
<h2 style="margin:0;font-size:17px;font-weight:700">{{planViewLabel}}</h2>
<span style="font-size:12px;color:#5E6B81">{{planCountLine}}</span>
</div>
<sc-if value="{{planShowFilters}}" hint-placeholder-val="{{ false }}">
<div role="group" aria-label="Filter by asset class" style="display:flex;flex-wrap:wrap;gap:8px;max-width:1240px">
<sc-for list="{{planFilters}}" as="f"><button type="button" aria-pressed="{{f.pressed}}" onClick="{{f.set}}" style="font:inherit;font-size:12px;font-weight:600;cursor:pointer;border:1px solid #C7CCD4;border-radius:999px;padding:5px 12px;background:{{f.pressed ? '#0C66E4' : '#fff'}};color:{{f.pressed ? '#fff' : '#44546F'}}">{{f.label}}</button></sc-for>
</div>
</sc-if>
<sc-if value="{{planHasItems}}" hint-placeholder-val="{{ false }}">
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;align-items:stretch;max-width:1240px">
<sc-for list="{{planItems}}" as="it">
<button type="button" class="dc-card" onClick="{{it.open}}" style="font:inherit;text-align:left;cursor:pointer;color:#172B4D;border:1px solid #DCDFE4;border-left:4px solid {{it.color}};min-height:0;padding:0;gap:0;overflow:hidden;border-radius:10px">
<sc-if value="{{it.glyphSrc}}" hint-placeholder-val="{{ false }}"><span style="display:flex;align-items:center;justify-content:center;width:100%;height:118px;background:linear-gradient(150deg,#F7FBFF 0%,#E8F1FC 100%);border-bottom:1px solid #E4ECF5;padding:6px 10px;box-sizing:border-box"><img src="{{it.glyphSrc}}" alt="" style="display:block;width:100%;height:106px;object-fit:contain"></span></sc-if>
<span style="display:flex;flex-direction:column;gap:8px;padding:12px 14px 13px;width:100%;flex:1;box-sizing:border-box">
<div style="display:flex;justify-content:space-between;gap:8px;align-items:flex-start;width:100%"><span style="display:flex;gap:10px;align-items:center;min-width:0"><span class="dc-tile" style="background:{{it.tint}};color:{{it.color}};flex:none">{{it.code}}</span><span style="min-width:0"><span style="display:block;font-size:15px;font-weight:700;line-height:1.25;overflow-wrap:anywhere">{{it.name}}</span><span style="display:block;font-size:11px;color:#5E6B81">{{it.meta}}</span><sc-if value="{{it.roleText}}" hint-placeholder-val="{{ false }}"><span aria-label="{{it.roleText}}" title="{{it.roleTooltip}}" style="display:flex;flex-wrap:wrap;gap:4px;margin-top:3px"><sc-for list="{{it.roleTags}}" as="rt"><span class="dc-role-chip" style="font-size:10px;font-weight:700;border-radius:999px;padding:2px 7px;background:#F3F0FF;color:#5E4DB2">{{rt}}</span></sc-for></span></sc-if></span></span><span class="dc-chip" style="background:{{it.statusBg}};color:{{it.statusFg}};white-space:nowrap">{{it.status}}</span></div>
<span style="display:block;font-size:12px;color:#44546F;line-height:1.45">{{it.summary}}</span>
<span style="display:block;font-size:11px;color:#5E6B81;margin-top:auto">{{it.footer}}</span>
</span>
</button>
</sc-for>
</div>
</sc-if>
<sc-if value="{{planNoItems}}" hint-placeholder-val="{{ false }}">
<div class="dc-card" style="max-width:760px;border-style:dashed;background:#F7F8FA;display:flex;flex-wrap:wrap;gap:12px;align-items:center"><span class="dc-tile" style="background:#E9F2FF;color:#0C66E4">0</span><p role="status" style="margin:0;font-size:14px;line-height:1.5;color:#172B4D;flex:1 1 300px">{{planEmptyText}}</p><sc-if value="{{planShowAdd}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn primary" onClick="{{planAdd}}">+ {{planAddLabel}}</button></sc-if></div>
</sc-if>
<sc-if value="{{planMsg}}" hint-placeholder-val="{{ false }}"><p role="status" style="margin:0;font-size:13px;color:#216E4E">{{planMsg}}</p></sc-if>
</sc-if>

<sc-if value="{{planIsWizard}}" hint-placeholder-val="{{ false }}">
<div class="dc-wizard-overlay" style="position:fixed;inset:0;background:rgba(9,30,66,.58);display:flex;align-items:center;justify-content:center;padding:24px;z-index:60">
<div role="dialog" aria-modal="true" aria-label="{{planWizardTitle}}" class="card dc-wizard-modal" style="width:min(1220px,96vw);max-height:94vh;overflow:hidden;display:flex;flex-direction:column;box-sizing:border-box;background:#fff;border-radius:10px;box-shadow:0 20px 56px rgba(9,30,66,.30);border-top:4px solid #0C66E4">
<header class="dc-wizard-header" style="display:flex;justify-content:space-between;gap:16px;align-items:flex-start;padding:18px 24px 14px;border-bottom:1px solid #DCDFE4">
<div style="min-width:0">
<div style="font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#5E6B81">{{planWizardEyebrow}}</div>
<h2 style="margin:2px 0 0;font-size:22px;font-weight:700;line-height:1.25;color:#172B4D">{{planWizardTitle}}</h2>
<div style="font-size:13px;color:#5E6B81;margin-top:2px">{{planWizardStepLine}}</div>
</div>
<button type="button" aria-label="Close add wizard" onClick="{{planWizardClose}}" style="border:1px solid #DCDFE4;background:#fff;color:#44546F;border-radius:6px;width:32px;height:32px;font-size:18px;line-height:1;cursor:pointer;flex:none">×</button>
</header>
<div class="dc-wizard-body" style="flex:1 1 auto;min-height:0;overflow:auto;overscroll-behavior:contain;padding:18px 24px;display:flex;flex-direction:column;gap:16px;box-sizing:border-box">
<ol aria-label="Steps" style="list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:6px">
<sc-for list="{{planSteps}}" as="s"><li><span class="dc-chip" style="background:{{s.bg}};color:{{s.fg}};font-size:12px;padding:5px 10px">{{s.label}}</span></li></sc-for>
</ol>
<sc-if value="{{planWizardHasSelection}}" hint-placeholder-val="{{ false }}">
<div class="dc-wizard-selection" style="display:flex;gap:12px;align-items:center;border:1px solid #DCDFE4;border-radius:8px;padding:10px 14px;background:#F7F8FA">
<sc-if value="{{planWizardSelection.glyphSrc}}" hint-placeholder-val="{{ false }}"><span class="dc-wizard-selection__media" style="width:120px;height:72px;flex:none;display:flex;align-items:center;justify-content:center;background:linear-gradient(150deg,#F7FBFF,#E8F1FC);border:1px solid #DCE3EC;border-radius:6px;overflow:hidden;padding:4px;box-sizing:border-box"><img src="{{planWizardSelection.glyphSrc}}" alt="" style="display:block;width:100%;height:100%;object-fit:contain"></span></sc-if>
<span class="dc-tile dc-wizard-selection__tile" style="width:42px;height:42px;background:{{planWizardSelection.tint}};color:{{planWizardSelection.color}};font-size:11px">{{planWizardSelection.code}}</span>
<div class="dc-wizard-selection__main" style="flex:1 1 auto;min-width:0">
<div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81">{{planWizardSelection.eyebrow}}</div>
<div style="font-size:16px;font-weight:700;color:#172B4D;line-height:1.3;overflow-wrap:anywhere">{{planWizardSelection.name}}</div>
<div style="font-size:12px;color:#5E6B81">{{planWizardSelection.meta}}</div>
<sc-if value="{{planWizardSelection.purpose}}"><p style="margin:4px 0;font-size:13px">{{planWizardSelection.purpose}}</p></sc-if>
<sc-if value="{{planWizardSelection.roleText}}" hint-placeholder-val="{{ false }}"><span aria-label="{{planWizardSelection.roleText}}" title="{{planWizardSelection.roleTooltip}}" style="display:flex;flex-wrap:wrap;gap:4px;margin-top:4px"><sc-for list="{{planWizardSelection.roleTags}}" as="rt"><span class="dc-role-chip" style="font-size:10px;font-weight:700;border-radius:999px;padding:2px 7px;background:#F3F0FF;color:#5E4DB2">{{rt}}</span></sc-for></span></sc-if>
</div>
<div class="dc-wizard-selection__cost" style="text-align:right;font-size:12px;color:#44546F;line-height:1.45;white-space:nowrap"><strong>{{planWizardSelection.capexText}}</strong><br><span style="font-size:11px;color:#5E6B81">{{planWizardSelection.capexNote}}</span><br>{{planWizardSelection.perText}}<br>{{planWizardSelection.readyText}}</div>
</div>
</sc-if>
<p style="margin:0;font-size:13px;color:#44546F;line-height:1.5">{{planWizardIntro}}</p>
<sc-if value="{{planWizardCostNote}}" hint-placeholder-val="{{ false }}"><div style="border:1px solid #DCE3EC;border-radius:8px;padding:12px 14px;background:#F7F9FC;font-size:13px;color:#44546F;line-height:1.55">{{planWizardCostNote}}</div></sc-if>
<sc-if value="{{planStepPick}}" hint-placeholder-val="{{ false }}">
<sc-if value="{{planStepPickRollout}}" hint-placeholder-val="{{ false }}">
<fieldset style="border:0;margin:0;padding:0;display:flex;flex-direction:column;gap:10px">
<legend style="font-size:14px;font-weight:700;color:#172B4D;padding:0;margin-bottom:8px">What are you planning a rollout for?</legend>
<div role="radiogroup" aria-label="Rollout system type" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:10px">
<sc-for list="{{planRolloutClassOptions}}" as="c"><button type="button" role="radio" aria-checked="{{c.checked}}" onClick="{{c.pick}}" style="font:inherit;text-align:left;cursor:pointer;color:#172B4D;border:{{c.border}};background:{{c.bg}};border-radius:7px;padding:12px 14px;display:flex;align-items:flex-start;gap:10px"><span style="width:18px;height:18px;border-radius:50%;border:2px solid {{c.ring}};background:#fff;display:flex;align-items:center;justify-content:center;flex:none;margin-top:1px;box-sizing:border-box"><span style="width:8px;height:8px;border-radius:50%;background:{{c.dot}}"></span></span><span><strong style="display:block;font-size:15px">{{c.label}}</strong><span style="display:block;font-size:12px;color:#5E6B81;line-height:1.4">{{c.description}}</span></span></button></sc-for>
</div>
</fieldset>
<sc-if value="{{planRolloutHasClass}}" hint-placeholder-val="{{ false }}">
<div style="display:flex;flex-direction:column;gap:8px;max-width:560px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600;color:#172B4D">{{planRolloutPickLabel}}
<select aria-label="{{planRolloutPickLabel}}" value="{{planDraft.optionKey}}" onChange="{{planSetRolloutOption}}" style="font:inherit;font-size:14px;font-weight:400;min-height:40px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><option value="">Choose…</option><sc-for list="{{planRolloutPickOptions}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select>
</label>
<sc-if value="{{planRolloutPickEmpty}}" hint-placeholder-val="{{ false }}"><div role="status" style="border:1px dashed #C7CCD4;border-radius:7px;padding:12px 14px;background:#F7F8FA;font-size:13px;color:#44546F">{{planRolloutPickEmptyText}}</div></sc-if>
<div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planRolloutPickNote}}</div>
</div>
</sc-if>
<sc-if value="{{planRolloutNoClass}}" hint-placeholder-val="{{ false }}"><div style="font-size:13px;color:#5E6B81">Choose Application or IT infrastructure above to open the system picker.</div></sc-if>
</sc-if>
<sc-if value="{{planStepPickCards}}" hint-placeholder-val="{{ false }}">
<sc-if value="{{planWizardApplications}}">
<div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">
<select aria-label="Filter applications" value="{{appArea}}" onChange="{{setAppArea}}" style="font:inherit;font-size:14px;max-width:100%;padding:8px;border:1px solid #B3C2D5;border-radius:6px;background:white">
<sc-for list="{{appAreas}}" as="area"><option value="{{area.value}}">{{area.label}}</option></sc-for>
</select><strong style="font-size:13px">{{appCount}}</strong></div>
</sc-if>
<sc-if value="{{planHasGated}}" hint-placeholder-val="{{ false }}">
<div style="border-left:3px solid #5E4DB2;background:#FAFBFD;border-radius:0 6px 6px 0;padding:8px 11px;display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;justify-content:space-between"><span style="flex:1 1 260px;font-size:12px;color:#44546F;line-height:1.45"><strong style="color:#172B4D">Strategic objectives unlock specialized systems.</strong> Choose up to three objectives in Strategy to unlock options marked <strong>Needs objective</strong>.</span><a href="/strategy" class="btn" style="border:1px solid #B3D4FF;background:#fff;color:#0055CC;text-decoration:none;display:inline-flex;align-items:center;padding:4px 10px;font-size:12px;white-space:nowrap">Open Strategy</a></div>
</sc-if>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(250px,100%),1fr));gap:10px">
<sc-for list="{{planOptions}}" as="o">
<sc-if value="{{planWizardApplications}}">
<article class="app-product" data-selected="{{o.pressed}}">
  <button class="app-pick" type="button" aria-disabled="{{o.locked}}" aria-pressed="{{o.pressed}}" onClick="{{o.pick}}">
    <span class="app-heading">
      <img src="{{o.glyphSrc}}" alt="">
      <span><strong>{{o.name}}</strong><span class="app-category">{{o.category}}</span></span>
    </span>
    <span class="app-facts"><span>{{o.capital}} capital</span><span>{{o.lead}}</span></span>
  </button>
  <footer>
    <span class="app-status" style="background:{{o.statusBg}};color:{{o.statusFg}}">{{o.status}}</span>
    <button type="button" class="app-more" aria-haspopup="dialog" aria-label="View details for {{o.name}}" onClick="{{o.openDetails}}">View details</button>
  </footer>
</article>
<dialog class="app-details" id="app-info-{{o.id}}" aria-labelledby="app-name-{{o.id}}">
  <header>
    <img src="{{o.glyphSrc}}" alt="">
    <div><h2 id="app-name-{{o.id}}">{{o.name}}</h2><span>{{o.meta}}</span></div>
    <button type="button" class="app-close" aria-label="Close application details" onClick="{{o.closeDetails}}" autofocus>×</button>
  </header>
  <div class="app-detail-body">
    <p>{{o.purpose}}</p>
    <dl>
      <dt>Capital cost</dt><dd>{{o.capital}}</dd>
      <dt>Operating cost</dt><dd>{{o.operating}}</dd>
      <dt>Implementation</dt><dd>{{o.lead}}</dd>
      <sc-if value="{{o.roleText}}"><dt>System roles</dt><dd title="{{o.roleTooltip}}">{{o.roleText}}</dd></sc-if>
    </dl>
    <section class="app-requirements" data-locked="{{o.locked}}">
      <h3>{{o.requirementTitle}}</h3>
      <sc-for list="{{o.requirements}}" as="req"><p>{{req}}</p></sc-for>
      <sc-for list="{{o.actions}}" as="act">
        <sc-if value="{{act.href}}"><a href="{{act.href}}">{{act.label}} →</a></sc-if>
        <sc-if value="{{act.pick}}"><button type="button" class="app-more" onClick="{{act.pick}}">{{act.label}} →</button></sc-if>
      </sc-for>
    </section>
    <sc-if value="{{o.related}}"><h3>Related investments</h3><p>{{o.related}}</p></sc-if>
  </div>
  <footer>
    <button type="button" class="btn" onClick="{{o.closeDetails}}">Back to catalogue</button>
    <sc-if value="{{o.canSelect}}"><button type="button" class="btn primary" onClick="{{o.choose}}">Select application</button></sc-if>
  </footer>
</dialog>
</sc-if>
<sc-if value="{{planStandardCards}}"><button type="button" onClick="{{o.pick}}" aria-pressed="{{o.pressed}}" style="font:inherit;text-align:left;cursor:pointer;color:#172B4D;border:{{o.border}};background:{{o.bg}};border-radius:7px;padding:0;display:flex;flex-direction:column;gap:0;overflow:hidden"><span style="display:flex;align-items:center;justify-content:center;width:100%;height:92px;background:linear-gradient(150deg,#F7FBFF 0%,#E8F1FC 100%);border-bottom:1px solid #E4ECF5;padding:5px 8px;box-sizing:border-box"><img src="{{o.glyphSrc}}" alt="" style="display:block;width:100%;height:82px;object-fit:contain"></span><span style="display:flex;flex-direction:column;gap:5px;padding:10px 12px 12px"><span style="display:flex;justify-content:space-between;gap:8px;align-items:flex-start"><strong style="font-size:14px;line-height:1.25;overflow-wrap:anywhere;min-width:0;flex:1">{{o.name}}</strong><span class="dc-chip" style="background:{{o.statusBg}};color:{{o.statusFg}};white-space:nowrap;flex:none">{{o.status}}</span></span><span style="font-size:12px;color:#5E6B81">{{o.meta}}</span><sc-if value="{{o.roleText}}" hint-placeholder-val="{{ false }}"><span aria-label="{{o.roleText}}" title="{{o.roleTooltip}}" style="display:flex;flex-wrap:wrap;gap:4px"><sc-for list="{{o.roleTags}}" as="rt"><span class="dc-role-chip" style="font-size:10px;font-weight:700;border-radius:999px;padding:2px 7px;background:#F3F0FF;color:#5E4DB2">{{rt}}</span></sc-for></span></sc-if><span style="font-size:12px;color:#44546F;line-height:1.4">{{o.detail}}</span></span></button></sc-if>
</sc-for>
</div>
<sc-if value="{{planNoOptions}}" hint-placeholder-val="{{ false }}"><div style="border:1px dashed #C7CCD4;border-radius:7px;padding:14px;background:#F7F8FA;font-size:13px;color:#44546F">{{planNoOptionsText}}</div></sc-if>
</sc-if>
</sc-if>
<sc-if value="{{planStepConfig}}" hint-placeholder-val="{{ false }}">
<sc-if value="{{planWizardShowDelivery}}" hint-placeholder-val="{{ false }}">
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px">
<sc-if value="{{planWizardShowRollout}}" hint-placeholder-val="{{ false }}">
<div style="display:flex;flex-direction:column;gap:6px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Rollout approach
<select value="{{planDraft.rollout}}" onChange="{{planSetRollout}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planRolloutOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planRolloutHelp}}</div>
</div>
</sc-if>
<sc-if value="{{planWizardShowCutover}}" hint-placeholder-val="{{ false }}">
<div style="display:flex;flex-direction:column;gap:6px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Cut-over
<select value="{{planDraft.cutover}}" onChange="{{planSetCutover}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planCutoverOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planCutoverHelp}}</div>
</div>
</sc-if>
<sc-if value="{{planWizardShowTrained}}" hint-placeholder-val="{{ false }}">
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">People trained, percent
<input type="number" min="0" max="100" step="5" value="{{planDraft.train}}" onInput="{{planSetTrain}}" onChange="{{planSetTrain}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label>
</sc-if>
<sc-if value="{{planWizardShowLicences}}" hint-placeholder-val="{{ false }}">
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Licences, percent
<input type="number" min="0" max="100" step="5" value="{{planDraft.licences}}" onInput="{{planSetLicences}}" onChange="{{planSetLicences}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label>
</sc-if>
</div>
</sc-if>
<sc-if value="{{planWizardShowRollout}}" hint-placeholder-val="{{ false }}"><div style="font-size:12px;color:#5E6B81;line-height:1.45">Training coverage: {{planWizardTrainingCoverageLine}}</div></sc-if>
<sc-if value="{{planWizardShowTrainingRolloutLine}}" hint-placeholder-val="{{ false }}"><div style="font-size:12px;color:#5E6B81;line-height:1.45">Rollout approach: {{planWizardRolloutLine}}. Training cost uses {{planRolloutHelp}}.</div></sc-if>
<sc-if value="{{planWizardAddons}}" hint-placeholder-val="{{ false }}">
<div style="border-top:1px solid #EBECF0;padding-top:12px;display:flex;flex-direction:column;gap:10px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600;max-width:360px">Tier
<select value="{{planDraft.tier}}" onChange="{{planSetTier}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTierOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<div><div class="dc-addon-table"><div class="dc-addon-head"><span>Add-on</span><span>Level</span><span>What this level offers</span><span style="text-align:right">Cost</span></div><sc-for list="{{planDraftAddonRows}}" as="a"><div class="dc-addon-row"><div><div class="dc-addon-name">{{a.label}}</div><div class="dc-addon-sub">{{a.description}}</div></div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="{{a.label}}" min="{{a.min}}" max="{{a.max}}" step="{{a.step}}" value="{{a.value}}" onInput="{{a.set}}" onChange="{{a.set}}"><span class="dc-addon-level">{{a.levelLabel}} · {{a.value}}%</span></div><div class="dc-addon-offer">{{a.bandDescription}}</div><div class="dc-addon-cost">{{a.costText}}</div></div></sc-for></div></div>
<div class="dc-cost-strip"><div class="dc-cost-item"><span class="dc-cost-label">Add-ons</span><strong>{{planDraftAddonCapexText}}</strong><span class="dc-cost-sub">{{planDraftAddonOpexText}}</span></div><div class="dc-cost-item"><span class="dc-cost-label">This component</span><strong>{{planDraftComponentCapexText}}</strong><span class="dc-cost-sub">{{planDraftComponentOpexText}}</span></div><div class="dc-cost-item"><span class="dc-cost-label">Whole-round plan estimate</span><strong>{{planDraftPlanCapitalText}}</strong><span class="dc-cost-sub">{{planDraftPlanOpexText}}</span></div><div class="dc-cost-note">Figures update as sliders move; saving runs the authoritative budget check.</div></div>
</div>
</sc-if>
<sc-if value="{{planWizardTraining}}" hint-placeholder-val="{{ false }}">
<div style="border-top:1px solid #EBECF0;padding-top:12px;display:flex;flex-direction:column;gap:12px">
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Training format<select value="{{planDraft.training_format}}" onChange="{{planSetTrainingFormat}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTrainingFormatOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:600">Training provider<select value="{{planDraft.training_provider}}" onChange="{{planSetTrainingProvider}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTrainingProviderOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
</div>
<div class="dc-slider-table"><div class="dc-slider-head dc-three"><span>Setting</span><span>Level</span><span>What this level offers</span></div><div class="dc-slider-row dc-three"><div class="dc-slider-label">Hours per person</div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="Hours per person" min="{{planTrainingHoursMin}}" max="{{planTrainingHoursMax}}" step="1" value="{{planDraft.training_hours}}" onInput="{{planSetTrainingHours}}" onChange="{{planSetTrainingHours}}"><span class="dc-addon-level">{{planDraft.training_hours}}h · {{planDraftHoursBandLabel}}</span></div><div class="dc-slider-offer">{{planDraftHoursBandDescription}}</div></div><div class="dc-slider-row dc-three"><div class="dc-slider-label">Hands-on practice, percent</div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="Hands-on practice, percent" min="{{planTrainingPracticeMin}}" max="{{planTrainingPracticeMax}}" step="5" value="{{planDraft.training_practice}}" onInput="{{planSetTrainingPractice}}" onChange="{{planSetTrainingPractice}}"><span class="dc-addon-level">{{planDraft.training_practice}}% · {{planDraftPracticeBandLabel}}</span></div><div class="dc-slider-offer">{{planDraftPracticeBandDescription}}</div></div><div class="dc-slider-row dc-three"><div class="dc-slider-label">Follow-up coaching, percent</div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="Follow-up coaching, percent" min="{{planTrainingCoachMin}}" max="{{planTrainingCoachMax}}" step="5" value="{{planDraft.training_coach}}" onInput="{{planSetTrainingCoach}}" onChange="{{planSetTrainingCoach}}"><span class="dc-addon-level">{{planDraft.training_coach}}% · {{planDraftCoachBandLabel}}</span></div><div class="dc-slider-offer">{{planDraftCoachBandDescription}}</div></div></div><div style="border:1px solid #DCDFE4;border-radius:7px;padding:10px 12px;background:#F7F8FA;display:flex;flex-direction:column;gap:4px;font-size:12px;color:#44546F">
<div>Training cost at these settings: <strong style="color:#172B4D">{{planDraftTrainingCostText}}</strong></div>
<div>Whole round plan estimate: <strong style="color:#172B4D">{{planDraftPlanCostText}}</strong></div>
</div>
</div>
</sc-if>
<sc-if value="{{planWizardRollout}}" hint-placeholder-val="{{ false }}">
<div style="border-top:1px solid #EBECF0;padding-top:12px;display:flex;flex-direction:column;gap:10px">
<div class="dc-addon-table"><div class="dc-addon-head"><span>Rollout asset</span><span>Level</span><span>What this level offers</span><span style="text-align:right">Cost</span></div><sc-for list="{{planDraftRolloutAssetRows}}" as="a"><div class="dc-addon-row"><div><div class="dc-addon-name">{{a.label}}</div><div class="dc-addon-sub">{{a.description}}</div></div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="{{a.label}}, percent" min="0" max="100" step="10" value="{{a.value}}" onInput="{{a.set}}" onChange="{{a.set}}"><span class="dc-addon-level">{{a.levelLabel}} · {{a.value}}%</span></div><div class="dc-addon-offer">{{a.bandDescription}}</div><div class="dc-addon-cost">{{a.costText}}</div></div></sc-for></div>
<div class="dc-cost-strip"><div class="dc-cost-item"><span class="dc-cost-label">Rollout assets</span><strong>{{planDraftAssetsCostText}}</strong></div><div class="dc-cost-item"><span class="dc-cost-label">Whole-round plan estimate</span><strong>{{planDraftPlanCapitalText}}</strong><span class="dc-cost-sub">{{planDraftPlanOpexText}}</span></div></div>
</div>
</sc-if>
<sc-if value="{{planWizardTrainingDefaults}}" hint-placeholder-val="{{ false }}"><div style="border:1px solid #EBECF0;border-radius:8px;padding:12px 14px;background:#F7F8FA;font-size:13px;color:#44546F;line-height:1.55">{{planWizardTrainingDefaults}}</div></sc-if>
<div class="dc-plan-notes">
<sc-if value="{{planWizardDeliveryNote}}" hint-placeholder-val="{{ false }}"><p>{{planWizardDeliveryNote}}</p></sc-if>
<p>{{planDraftSummary}}</p>
</div>
</sc-if>
<sc-if value="{{planStepReview}}" hint-placeholder-val="{{ false }}">
<div style="border:1px solid #DCDFE4;border-radius:7px;padding:14px 16px;background:#F7F8FA;display:flex;flex-direction:column;gap:7px">
<sc-for list="{{planReview}}" as="r"><div style="display:flex;justify-content:space-between;gap:14px;font-size:13px"><span style="color:#5E6B81">{{r.k}}</span><strong style="text-align:right">{{r.v}}</strong></div></sc-for>
</div>
</sc-if>
<sc-if value="{{planError}}" hint-placeholder-val="{{ false }}"><p role="alert" style="margin:0;font-size:13px;color:#AE2E24">{{planError}}</p></sc-if>
</div>
<footer class="dc-wizard-footer" style="display:flex;gap:10px;flex-wrap:wrap;align-items:center;padding:13px 24px;border-top:1px solid #DCDFE4;background:#FAFBFC">
<sc-if value="{{planMsg}}" hint-placeholder-val="{{ false }}"><span role="status" style="font-size:13px;color:#216E4E">{{planMsg}}</span></sc-if>
<span style="flex:1 1 auto"></span>
<button type="button" class="btn" onClick="{{planWizardClose}}" style="border:1px solid #C7CCD4;background:#fff;color:#172B4D">Close</button>
<sc-if value="{{planStepBack}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn" onClick="{{planWizardPrev}}" style="border:1px solid #DCDFE4;background:#fff;color:#172B4D">Previous</button></sc-if>
<sc-if value="{{planStepNext}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn primary" onClick="{{planWizardNext}}" style="opacity:{{planNextOpacity}}">{{planNextLabel}}</button></sc-if>
<sc-if value="{{planStepSave}}" hint-placeholder-val="{{ false }}"><button type="button" class="btn primary" onClick="{{planWizardSave}}" style="opacity:{{planSaveOpacity}}">{{planSaveLabel}}</button></sc-if>
</footer>
</div>
</div>
</sc-if>

<sc-if value="{{planModalOpen}}" hint-placeholder-val="{{ false }}">
<div style="position:fixed;inset:0;background:rgba(9,30,66,.58);display:flex;align-items:center;justify-content:center;padding:24px;z-index:60">
<div role="dialog" aria-modal="true" aria-label="{{planModal.title}}" class="card" style="width:min(1220px,96vw);max-height:94vh;overflow:hidden;display:flex;flex-direction:column;box-sizing:border-box;background:#fff;border-radius:10px;box-shadow:0 20px 56px rgba(9,30,66,.30);border-top:4px solid {{planModal.accent}}">
<header style="display:flex;justify-content:space-between;gap:16px;align-items:flex-start;padding:18px 24px 14px;border-bottom:1px solid #DCDFE4">
<div style="display:flex;gap:12px;align-items:flex-start;min-width:0">
<sc-if value="{{planModal.glyphSrc}}" hint-placeholder-val="{{ false }}"><span style="width:120px;height:72px;flex:none;display:flex;align-items:center;justify-content:center;background:linear-gradient(150deg,#F7FBFF,#E8F1FC);border:1px solid #DCE3EC;border-radius:6px;overflow:hidden;padding:4px;box-sizing:border-box"><img src="{{planModal.glyphSrc}}" alt="" style="display:block;width:100%;height:100%;object-fit:contain"></span></sc-if>
<span class="dc-tile" style="width:42px;height:42px;background:{{planModal.tint}};color:{{planModal.accent}};font-size:11px">{{planModal.code}}</span>
<div style="min-width:0">
<div style="font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#5E6B81">{{planModal.eyebrow}}</div>
<h2 style="margin:2px 0 0;font-size:22px;font-weight:700;line-height:1.25;color:#172B4D">{{planModal.title}}</h2>
<div style="font-size:13px;color:#5E6B81;margin-top:2px">{{planModal.subtitle}}</div>
<sc-if value="{{planModal.roleText}}" hint-placeholder-val="{{ false }}"><span aria-label="{{planModal.roleText}}" title="{{planModal.roleTooltip}}" style="display:flex;flex-wrap:wrap;gap:4px;margin-top:5px"><sc-for list="{{planModal.roleTags}}" as="rt"><span class="dc-role-chip" style="font-size:10px;font-weight:700;border-radius:999px;padding:2px 7px;background:#F3F0FF;color:#5E4DB2">{{rt}}</span></sc-for></span></sc-if>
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
<div><div class="dc-addon-table"><div class="dc-addon-head"><span>Add-on</span><span>Level</span><span>What this level offers</span><span style="text-align:right">Cost</span></div><sc-for list="{{planModal.addonRows}}" as="a"><div class="dc-addon-row"><div><div class="dc-addon-name">{{a.label}}</div><div class="dc-addon-sub">{{a.description}}</div></div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="{{a.label}}" min="{{a.min}}" max="{{a.max}}" step="{{a.step}}" value="{{a.value}}" onInput="{{a.set}}" onChange="{{a.set}}"><span class="dc-addon-level">{{a.levelLabel}} · {{a.value}}%</span></div><div class="dc-addon-offer">{{a.bandDescription}}</div><div class="dc-addon-cost">{{a.costText}}</div></div></sc-for></div></div>
</sc-if>
<sc-if value="{{planModal.inheritedPlanTraining}}" hint-placeholder-val="{{ false }}">
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Training format<select value="{{planModal.training_format}}" onChange="{{planModal.setTrainingFormat}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTrainingFormatOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Training provider<select value="{{planModal.training_provider}}" onChange="{{planModal.setTrainingProvider}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTrainingProviderOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
</div>
<div class="dc-slider-table"><div class="dc-slider-head dc-three"><span>Setting</span><span>Level</span><span>What this level offers</span></div><div class="dc-slider-row dc-three"><div class="dc-slider-label">Hours per person</div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="Hours per person" min="{{planModal.trainingHoursMin}}" max="{{planModal.trainingHoursMax}}" step="1" value="{{planModal.training_hours}}" onInput="{{planModal.setTrainingHours}}" onChange="{{planModal.setTrainingHours}}"><span class="dc-addon-level">{{planModal.training_hours}}h · {{planModal.hoursBandLabel}}</span></div><div class="dc-slider-offer">{{planModal.hoursBandDescription}}</div></div><div class="dc-slider-row dc-three"><div class="dc-slider-label">Hands-on practice, percent</div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="Hands-on practice, percent" min="{{planModal.trainingPracticeMin}}" max="{{planModal.trainingPracticeMax}}" step="5" value="{{planModal.training_practice}}" onInput="{{planModal.setTrainingPractice}}" onChange="{{planModal.setTrainingPractice}}"><span class="dc-addon-level">{{planModal.training_practice}}% · {{planModal.practiceBandLabel}}</span></div><div class="dc-slider-offer">{{planModal.practiceBandDescription}}</div></div><div class="dc-slider-row dc-three"><div class="dc-slider-label">Follow-up coaching, percent</div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="Follow-up coaching, percent" min="{{planModal.trainingCoachMin}}" max="{{planModal.trainingCoachMax}}" step="5" value="{{planModal.training_coach}}" onInput="{{planModal.setTrainingCoach}}" onChange="{{planModal.setTrainingCoach}}"><span class="dc-addon-level">{{planModal.training_coach}}% · {{planModal.coachBandLabel}}</span></div><div class="dc-slider-offer">{{planModal.coachBandDescription}}</div></div></div>
</sc-if>
<sc-if value="{{planModal.inheritedPlanShowDelivery}}" hint-placeholder-val="{{ false }}">
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px">
<sc-if value="{{planModal.inheritedPlanShowRolloutFields}}" hint-placeholder-val="{{ false }}">
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Rollout approach<select value="{{planModal.rollout}}" onChange="{{planModal.setRollout}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planRolloutOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
</sc-if>
<sc-if value="{{planModal.inheritedPlanShowRolloutFields}}" hint-placeholder-val="{{ false }}">
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Cut-over<select value="{{planModal.cutover}}" onChange="{{planModal.setCutover}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planCutoverOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
</sc-if>
<sc-if value="{{planModal.inheritedPlanShowTrainingFields}}" hint-placeholder-val="{{ false }}">
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">People trained, percent<input type="number" min="0" max="100" step="5" value="{{planModal.train}}" onInput="{{planModal.setTrain}}" onChange="{{planModal.setTrain}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label>
</sc-if>
<sc-if value="{{planModal.inheritedPlanShowRolloutFields}}" hint-placeholder-val="{{ false }}">
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Licences, percent<input type="number" min="0" max="100" step="5" value="{{planModal.licences}}" onInput="{{planModal.setLicences}}" onChange="{{planModal.setLicences}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label>
</sc-if>
</div>
</sc-if>
<sc-if value="{{planModal.inheritedPlanShowRolloutFields}}" hint-placeholder-val="{{ false }}"><div style="font-size:12px;color:#5E6B81">Training coverage: {{planModal.trainingCoverageLine}}</div></sc-if>
<sc-if value="{{planModal.inheritedPlanTraining}}" hint-placeholder-val="{{ false }}"><div style="font-size:12px;color:#5E6B81">System plan defaults: cut-over {{planModal.cutoverLabel}}, {{planModal.licenceText}}. Rollout approach is set on the Rollout screen.</div></sc-if>
<sc-if value="{{planModal.deliveryManagedNote}}" hint-placeholder-val="{{ false }}"><div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planModal.deliveryManagedNote}}</div></sc-if>
<div class="dc-cost-strip"><div class="dc-cost-item"><span class="dc-cost-label">Add-ons</span><strong>{{planModal.addonCapexText}}</strong><span class="dc-cost-sub">{{planModal.addonOpexText}}</span></div><div class="dc-cost-item"><span class="dc-cost-label">This component</span><strong>{{planModal.componentCapexText}}</strong><span class="dc-cost-sub">{{planModal.componentOpexText}}</span></div><div class="dc-cost-item"><span class="dc-cost-label">Whole-round plan estimate</span><strong>{{planModal.planCapitalText}}</strong><span class="dc-cost-sub">{{planModal.planOpexText}}</span></div><div class="dc-cost-note">Figures update as sliders move; saving runs the authoritative budget check.</div></div>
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
<div><div style="font-size:12px;color:#5E6B81;line-height:1.4">Capital cost (paid over lead time)</div><strong style="font-size:15px;line-height:1.5">{{planModal.capexText}}</strong></div>
<div><div style="font-size:12px;color:#5E6B81;line-height:1.4">Operating cost per round from go-live</div><strong style="font-size:15px;line-height:1.5">{{planModal.perText}}</strong></div>
<div><div style="font-size:12px;color:#5E6B81;line-height:1.4">Lead time</div><strong style="font-size:15px;line-height:1.5">{{planModal.readyText}}</strong></div>
</div>
<sc-if value="{{planModal.costPolicyNote}}" hint-placeholder-val="{{ false }}"><div style="border:1px solid #DCE3EC;border-radius:7px;padding:11px 13px;background:#F7F9FC;font-size:12.5px;color:#44546F;line-height:1.55">{{planModal.costPolicyNote}}</div></sc-if>
<sc-if value="{{planModal.slipText}}" hint-placeholder-val="{{ false }}"><div role="note" style="font-size:12px;color:#A54800;background:#FFF3EB;border-radius:5px;padding:8px 10px;line-height:1.45">{{planModal.slipText}}</div></sc-if>
<sc-if value="{{planModal.adoptionText}}" hint-placeholder-val="{{ false }}"><div style="font-size:12px;color:#216E4E">{{planModal.adoptionText}}</div></sc-if>
</section>
<sc-if value="{{planModal.editable}}" hint-placeholder-val="{{ false }}">
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:12px;background:#FAFBFC">
<h3 style="margin:0;font-size:14px;font-weight:700">Tier and add-ons</h3>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F;max-width:340px">Tier<select value="{{planModal.tier}}" onChange="{{planModal.setTier}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTierOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<div style="font-size:11px;color:#5E6B81">Cost effect: {{planModal.tierCostText}}</div>
<div><div class="dc-addon-table"><div class="dc-addon-head"><span>Add-on</span><span>Level</span><span>What this level offers</span><span style="text-align:right">Cost</span></div><sc-for list="{{planModal.addonRows}}" as="a"><div class="dc-addon-row"><div><div class="dc-addon-name">{{a.label}}</div><div class="dc-addon-sub">{{a.description}}</div></div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="{{a.label}}" min="{{a.min}}" max="{{a.max}}" step="{{a.step}}" value="{{a.value}}" onInput="{{a.set}}" onChange="{{a.set}}"><span class="dc-addon-level">{{a.levelLabel}} · {{a.value}}%</span></div><div class="dc-addon-offer">{{a.bandDescription}}</div><div class="dc-addon-cost">{{a.costText}}</div></div></sc-for></div></div>
<div class="dc-cost-strip"><div class="dc-cost-item"><span class="dc-cost-label">Add-ons</span><strong>{{planModal.addonCapexText}}</strong><span class="dc-cost-sub">{{planModal.addonOpexText}}</span></div><div class="dc-cost-item"><span class="dc-cost-label">This component</span><strong>{{planModal.componentCapexText}}</strong><span class="dc-cost-sub">{{planModal.componentOpexText}}</span></div><div class="dc-cost-item"><span class="dc-cost-label">Whole-round plan estimate</span><strong>{{planModal.planCapitalText}}</strong><span class="dc-cost-sub">{{planModal.planOpexText}}</span></div><div class="dc-cost-note">Figures update as sliders move; saving runs the authoritative budget check.</div></div>
<div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planModal.deliveryManagedNote}}</div>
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
<div><div style="font-size:12px;color:#5E6B81;line-height:1.4">Capital cost (paid over lead time)</div><strong style="font-size:15px;line-height:1.5">{{planModal.capexText}}</strong></div>
<div><div style="font-size:12px;color:#5E6B81;line-height:1.4">Operating cost per round from go-live</div><strong style="font-size:15px;line-height:1.5">{{planModal.perText}}</strong></div>
<div><div style="font-size:12px;color:#5E6B81;line-height:1.4">Lead time</div><strong style="font-size:15px;line-height:1.5">{{planModal.readyText}}</strong></div>
</div>
<sc-if value="{{planModal.costPolicyNote}}" hint-placeholder-val="{{ false }}"><div style="border:1px solid #DCE3EC;border-radius:7px;padding:11px 13px;background:#F7F9FC;font-size:12.5px;color:#44546F;line-height:1.55">{{planModal.costPolicyNote}}</div></sc-if>
<sc-if value="{{planModal.slipText}}" hint-placeholder-val="{{ false }}"><div role="note" style="font-size:12px;color:#A54800;background:#FFF3EB;border-radius:5px;padding:8px 10px;line-height:1.45">{{planModal.slipText}}</div></sc-if>
<sc-if value="{{planModal.adoptionText}}" hint-placeholder-val="{{ false }}"><div style="font-size:12px;color:#216E4E">{{planModal.adoptionText}}</div></sc-if>
</section>
<sc-if value="{{planModal.editable}}" hint-placeholder-val="{{ false }}">
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:12px;background:#FAFBFC">
<h3 style="margin:0;font-size:14px;font-weight:700">Tier and add-ons</h3>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F;max-width:340px">Tier<select value="{{planModal.tier}}" onChange="{{planModal.setTier}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTierOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<div style="font-size:11px;color:#5E6B81">Cost effect: {{planModal.tierCostText}}</div>
<div><div class="dc-addon-table"><div class="dc-addon-head"><span>Add-on</span><span>Level</span><span>What this level offers</span><span style="text-align:right">Cost</span></div><sc-for list="{{planModal.addonRows}}" as="a"><div class="dc-addon-row"><div><div class="dc-addon-name">{{a.label}}</div><div class="dc-addon-sub">{{a.description}}</div></div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="{{a.label}}" min="{{a.min}}" max="{{a.max}}" step="{{a.step}}" value="{{a.value}}" onInput="{{a.set}}" onChange="{{a.set}}"><span class="dc-addon-level">{{a.levelLabel}} · {{a.value}}%</span></div><div class="dc-addon-offer">{{a.bandDescription}}</div><div class="dc-addon-cost">{{a.costText}}</div></div></sc-for></div></div>
<div class="dc-cost-strip"><div class="dc-cost-item"><span class="dc-cost-label">Add-ons</span><strong>{{planModal.addonCapexText}}</strong><span class="dc-cost-sub">{{planModal.addonOpexText}}</span></div><div class="dc-cost-item"><span class="dc-cost-label">This component</span><strong>{{planModal.componentCapexText}}</strong><span class="dc-cost-sub">{{planModal.componentOpexText}}</span></div><div class="dc-cost-item"><span class="dc-cost-label">Whole-round plan estimate</span><strong>{{planModal.planCapitalText}}</strong><span class="dc-cost-sub">{{planModal.planOpexText}}</span></div><div class="dc-cost-note">Figures update as sliders move; saving runs the authoritative budget check.</div></div>
<div style="font-size:12px;color:#5E6B81;line-height:1.45">{{planModal.deliveryManagedNote}}</div>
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
<div style="display:flex;flex-direction:column;gap:5px"><label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Licences, percent<input type="number" min="0" max="100" step="5" value="{{planModal.licences}}" onInput="{{planModal.setLicences}}" onChange="{{planModal.setLicences}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label><div style="font-size:11px;color:#5E6B81;line-height:1.4">Share of the unit's people licensed to use it.</div></div>
</div>
<div style="font-size:12px;color:#5E6B81;line-height:1.45">Training coverage: {{planModal.trainingCoverageLine}}</div>
</section>
</sc-if>
<sc-if value="{{planModal.isOwned}}" hint-placeholder-val="{{ false }}">
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:8px">
<h3 style="margin:0;font-size:14px;font-weight:700">Rollout record</h3>
<sc-if value="{{planModal.supportsInvoices}}"><button class="btn" type="button" onClick="{{showInvoices}}">View invoice operations</button></sc-if>
<sc-for list="{{planModal.planRows}}" as="r"><div style="display:flex;justify-content:space-between;gap:12px;font-size:13px"><span style="color:#5E6B81">{{r.k}}</span><strong>{{r.v}}</strong></div></sc-for>
</section>
</sc-if>
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:12px;background:#FAFBFC">
<h3 style="margin:0;font-size:14px;font-weight:700">Complementary rollout assets</h3>
<div class="dc-addon-table"><div class="dc-addon-head"><span>Rollout asset</span><span>Level</span><span>What this level offers</span><span style="text-align:right">Cost</span></div><sc-for list="{{planModal.rolloutAssetRows}}" as="a"><div class="dc-addon-row"><div><div class="dc-addon-name">{{a.label}}</div><div class="dc-addon-sub">{{a.description}}</div></div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="{{a.label}}, percent" min="0" max="100" step="10" value="{{a.value}}" onInput="{{a.set}}" onChange="{{a.set}}"><span class="dc-addon-level">{{a.levelLabel}} · {{a.value}}%</span></div><div class="dc-addon-offer">{{a.bandDescription}}</div><div class="dc-addon-cost">{{a.costText}}</div></div></sc-for></div>
<div class="dc-cost-strip"><div class="dc-cost-item"><span class="dc-cost-label">Rollout assets</span><strong>{{planModal.assetsCostText}}</strong></div><div class="dc-cost-item"><span class="dc-cost-label">Whole-round plan estimate</span><strong>{{planModal.planCapitalText}}</strong><span class="dc-cost-sub">{{planModal.planOpexText}}</span></div></div>
</section>
<section style="border:1px solid #DCDFE4;border-radius:8px;padding:14px 16px;display:flex;flex-direction:column;gap:10px">
<h3 style="margin:0;font-size:14px;font-weight:700">System context</h3>
<sc-if value="{{planModal.what}}" hint-placeholder-val="{{ false }}"><p style="margin:0;font-size:13px;color:#44546F;line-height:1.5">{{planModal.what}}</p></sc-if>
<sc-if value="{{planModal.hasUnits}}" hint-placeholder-val="{{ false }}"><div><div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:#5E6B81;margin-bottom:5px">Units served</div><div style="display:flex;flex-wrap:wrap;gap:6px"><sc-for list="{{planModal.units}}" as="u"><span class="dc-chip" style="background:#E9F2FF;color:#0055CC">{{u}}</span></sc-for></div></div></sc-if>
<sc-if value="{{planModal.hasCaps}}" hint-placeholder-val="{{ false }}"><div style="display:flex;flex-direction:column;gap:6px"><sc-for list="{{planModal.caps}}" as="c"><div style="display:grid;grid-template-columns:minmax(0,1fr) 120px 40px;gap:8px;align-items:center;font-size:12px"><span>{{c.label}}</span><span class="dc-meter" style="margin:0"><span style="width:{{c.pct}}%;background:#0C66E4"></span></span><strong style="text-align:right">{{c.levelText}}</strong></div></sc-for></div></sc-if>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;font-size:12px"><div style="display:flex;flex-direction:column;gap:3px"><span style="color:#5E6B81;font-size:12px">Capital cost</span><strong style="font-size:14px">{{planModal.capexText}}</strong></div><div style="display:flex;flex-direction:column;gap:3px"><span style="color:#5E6B81;font-size:12px">Operating cost/round from go-live</span><strong style="font-size:14px">{{planModal.perText}}</strong></div><div style="display:flex;flex-direction:column;gap:3px"><span style="color:#5E6B81;font-size:12px">Lead time</span><strong style="font-size:14px">{{planModal.readyText}}</strong></div></div>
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
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">People trained, percent<input type="number" min="0" max="100" step="5" value="{{planModal.train}}" onInput="{{planModal.setTrain}}" onChange="{{planModal.setTrain}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;color:#172B4D"></label>
<sc-if value="{{planModal.isExistingTraining}}" hint-placeholder-val="{{ false }}"><div style="display:flex;flex-direction:column;justify-content:flex-end;gap:4px;font-size:11px;color:#5E6B81;line-height:1.4"><div>Existing system: rollout and cut-over do not apply.</div><div>Training cost uses {{planModal.rolloutHelp}} per person.</div></div></sc-if>
<sc-if value="{{planModal.showTrainingRolloutContext}}" hint-placeholder-val="{{ false }}"><div style="display:flex;flex-direction:column;justify-content:flex-end;gap:4px;font-size:11px;color:#5E6B81;line-height:1.4"><div>Rollout approach: {{planModal.rolloutLabel}} (set on Rollout screen)</div><div>Training cost uses {{planModal.rolloutHelp}}</div></div></sc-if>
</div>
<div style="border-top:1px solid #EBECF0;padding-top:12px;display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px">
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Training format<select value="{{planModal.training_format}}" onChange="{{planModal.setTrainingFormat}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTrainingFormatOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
<label style="display:flex;flex-direction:column;gap:6px;font-size:12px;font-weight:600;color:#44546F">Training provider<select value="{{planModal.training_provider}}" onChange="{{planModal.setTrainingProvider}}" style="font:inherit;font-size:14px;font-weight:400;min-height:38px;border:1px solid #C7CCD4;border-radius:4px;padding:0 8px;background:#fff;color:#172B4D"><sc-for list="{{planTrainingProviderOpts}}" as="o"><option value="{{o.v}}">{{o.label}}</option></sc-for></select></label>
</div>
<div class="dc-slider-table"><div class="dc-slider-head dc-three"><span>Setting</span><span>Level</span><span>What this level offers</span></div><div class="dc-slider-row dc-three"><div class="dc-slider-label">Hours per person</div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="Hours per person" min="{{planModal.trainingHoursMin}}" max="{{planModal.trainingHoursMax}}" step="1" value="{{planModal.training_hours}}" onInput="{{planModal.setTrainingHours}}" onChange="{{planModal.setTrainingHours}}"><span class="dc-addon-level">{{planModal.training_hours}}h · {{planModal.hoursBandLabel}}</span></div><div class="dc-slider-offer">{{planModal.hoursBandDescription}}</div></div><div class="dc-slider-row dc-three"><div class="dc-slider-label">Hands-on practice, percent</div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="Hands-on practice, percent" min="{{planModal.trainingPracticeMin}}" max="{{planModal.trainingPracticeMax}}" step="5" value="{{planModal.training_practice}}" onInput="{{planModal.setTrainingPractice}}" onChange="{{planModal.setTrainingPractice}}"><span class="dc-addon-level">{{planModal.training_practice}}% · {{planModal.practiceBandLabel}}</span></div><div class="dc-slider-offer">{{planModal.practiceBandDescription}}</div></div><div class="dc-slider-row dc-three"><div class="dc-slider-label">Follow-up coaching, percent</div><div class="dc-addon-slider"><input type="range" class="dc-range" aria-label="Follow-up coaching, percent" min="{{planModal.trainingCoachMin}}" max="{{planModal.trainingCoachMax}}" step="5" value="{{planModal.training_coach}}" onInput="{{planModal.setTrainingCoach}}" onChange="{{planModal.setTrainingCoach}}"><span class="dc-addon-level">{{planModal.training_coach}}% · {{planModal.coachBandLabel}}</span></div><div class="dc-slider-offer">{{planModal.coachBandDescription}}</div></div></div><div class="dc-cost-strip"><div class="dc-cost-item"><span class="dc-cost-label">Training cost at these settings</span><strong>{{planModal.trainingCostText}}</strong></div><div class="dc-cost-item"><span class="dc-cost-label">Whole-round plan estimate</span><strong>{{planModal.planCostText}}</strong></div></div>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;border-top:1px solid #EBECF0;padding-top:10px"><div><div style="font-size:11px;color:#5E6B81">System cut-over</div><strong style="font-size:13px">{{planModal.cutoverLabel}}</strong></div><div><div style="font-size:11px;color:#5E6B81">System licences</div><strong style="font-size:13px">{{planModal.licenceText}}</strong></div></div>
<div style="font-size:11px;color:#5E6B81;line-height:1.45">Rollout approach, cut-over and licences are set on the Rollout screen and stay unchanged here.</div>
<sc-if value="{{planModal.isExistingTraining}}" hint-placeholder-val="{{ false }}"><div style="font-size:11px;color:#5E6B81;line-height:1.45">Existing system: rollout and cut-over do not apply. Only training coverage and program design are saved.</div></sc-if>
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
