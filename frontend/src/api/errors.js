// Turn any API failure into one plain sentence a student or instructor can act on.
// Never returns objects, codes or stack traces: the server's machine-readable
// detail ({code, field}, validation arrays) is mapped to friendly text here.

const CODE_MESSAGES = {
  not_found: "That item no longer exists. Reload the page to see the latest state.",
  invalid_input: "Some values were not accepted. Check your entries and try again.",
  invalid_reference: "This decision refers to something that is no longer available. Reload and try again.",
  conflicting_commands: "Two of your decisions conflict with each other. Remove one and try again.",
  unaffordable: "There is not enough capital for this decision.",
  revision_conflict: "Someone on your team saved a change at the same time. Reload to see the latest decisions.",
  locked: "This round is locked, so decisions can no longer be changed.",
  round_state: "This action is not available at this point in the round.",
  pack_mismatch: "This simulation's case content is out of date. Ask your instructor to reset the section.",
  scope_exists: "That item already exists.",
  unsupported_operation: "That action is not supported here.",
  arrival_after_game_end: "This would arrive after the simulation ends.",
  instance_paused: "Your instructor has paused the simulation. Try again once it resumes.",
  schedule_claim_lost: "The round was being advanced at the same moment. Reload and try again.",
  invalid_output: "The simulation could not produce a valid result for this decision. Try a different choice.",
};

export function errorMessage(error, fallback = "Something went wrong. Please try again.") {
  if (!error?.response) {
    return error?.request ? "The server could not be reached. Check your connection and try again." : fallback;
  }
  const { status, data } = error.response;
  const detail = data?.detail;
  if (typeof detail === "string" && detail.trim()) return detail;
  if (detail && typeof detail === "object" && !Array.isArray(detail) && typeof detail.code === "string") {
    return CODE_MESSAGES[detail.code] || fallback;
  }
  if (status === 401) return "Your session has ended. Please sign in again.";
  if (status === 403) return "You do not have access to this page.";
  if (status >= 500) return "The server had a problem. Please try again in a moment.";
  return fallback;
}

export function errorCode(error) {
  const detail = error?.response?.data?.detail;
  return detail && typeof detail === "object" && !Array.isArray(detail) ? detail.code : undefined;
}
