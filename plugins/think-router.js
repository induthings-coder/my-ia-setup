// think-router.js — ccr 2.0.0 CUSTOM_ROUTER_PATH module.
//
// ccr's built-in `think` rule fires on ANY `thinking` field (`e.body.thinking && Router.think`),
// so it sends to Opus:
//   - Claude Code's auto-mode safety classifier: `claude-sonnet-5` + `thinking: {type: "disabled"}`
//     (2026-11-29: 95 calls, ~4.4M Opus input tokens in a "local" session);
//   - every normal Claude Code 2.1.332 turn, which carries `thinking: {type: "adaptive"}` and
//     `output_config.effort: "high"` by default.
//
// Policy here: the think route is only for an explicit request for more reasoning:
//   - `thinking.type === "enabled"` (legacy explicit budget_tokens), or
//   - `output_config.effort` above Claude Code's default "high" ("xhigh" or "max").
// Everything else takes the route it would get without the think rule.
//
// ccr calls this before its own rules. Returning a model id ("provider,model") uses it; returning
// null hands the request to the built-in rules unchanged (including any edits made to req.body).

const EXPLICIT_EFFORTS = new Set(["xhigh", "max"]);

module.exports = async function thinkRouter(req, config) {
  const body = req.body || {};
  const R = config.Router || {};
  const model = String(body.model || "");
  const thinking = body.thinking;

  // "provider,model" ids bypass every rule in ccr; leave them alone.
  if (model.includes(",") || !thinking || !R.think) return null;

  // `disabled` means "no thinking": drop the field, then the built-in rules route exactly as if it
  // had never been sent. Omitting it is equivalent for the Anthropic API.
  if (thinking.type === "disabled") {
    delete body.thinking;
    req.log?.info(`think-router: dropped thinking=disabled for ${model}`);
    return null;
  }

  const effort = body.output_config?.effort;
  if (thinking.type === "enabled" || EXPLICIT_EFFORTS.has(effort)) {
    return null; // explicit request: built-in rules apply, so `think` can fire
  }

  // Implicit thinking (adaptive at default effort): keep the field, skip only the think rule.
  // Rules that the built-in chain checks before `think` hand back to it (return null);
  // longContext is checked here because ccr skips its own rules once this returns a model.
  const threshold = R.longContextThreshold || 60000;
  if (R.longContext && req.tokenCount > threshold) return null;

  const sys = Array.isArray(body.system) ? body.system : [];
  if (sys.length > 1 && String(sys[1]?.text || "").startsWith("<CCR-SUBAGENT-MODEL>")) return null;
  if (R.background && model.includes("claude") && model.includes("haiku")) return null;
  if (R.webSearch && Array.isArray(body.tools) && body.tools.some((t) => t.type?.startsWith("web_search"))) {
    return null;
  }

  req.log?.info(`think-router: implicit thinking (${thinking.type}/${effort || "-"}) for ${model} -> default`);
  return R.default || null;
};
