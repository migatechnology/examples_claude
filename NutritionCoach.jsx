import { useState, useReducer, useEffect, useRef } from "react";
import {
  Home, ShoppingBag, ChefHat, User, Camera, Plus, Trash2,
  Check, ChevronRight, ChevronLeft, RefreshCw, X,
  Flame, Clock, Zap, Leaf, Droplets, Package, Apple,
  AlertCircle, CheckCircle, Activity, Dumbbell,
} from "lucide-react";

// ─────────────────────────────────────────────────────────
// DESIGN TOKENS
// ─────────────────────────────────────────────────────────
const C = {
  // Greens
  green900: "#1B4332",
  green800: "#2D6A4F",
  green700: "#40916C",
  green500: "#52B788",
  green300: "#95D5B2",
  green100: "#D8F3DC",
  green50:  "#F0FDF4",
  // Terracota / Amber
  terra600: "#D4541A",
  terra500: "#E76F51",
  terra400: "#F4A261",
  terra100: "#FEE5D7",
  terra50:  "#FEF6F2",
  // Neutrals cálidos
  neu900: "#1C1917",
  neu700: "#44403C",
  neu500: "#78716C",
  neu400: "#A8A29E",
  neu300: "#D6D3D1",
  neu200: "#E7E5E4",
  neu100: "#F5F5F4",
  neu50:  "#FAFAF9",
  // Fondos
  bg:     "#FAF8F5",
  bgCard: "#FFFFFF",
  white:  "#FFFFFF",
  shadow: "rgba(28, 25, 23, 0.07)",
};

// ─────────────────────────────────────────────────────────
// STORAGE (window.storage — Claude artifacts)
// ─────────────────────────────────────────────────────────
async function storageGet(key) {
  try {
    return (await window.storage.get({ key, shared: false })) ?? null;
  } catch {
    return null;
  }
}
async function storageSet(key, value) {
  try {
    await window.storage.set({ key, value, shared: false });
  } catch (e) {
    console.warn("storage set:", e);
  }
}

// ─────────────────────────────────────────────────────────
// CLAUDE API (Artefactos impulsados por IA — sin API key)
// ─────────────────────────────────────────────────────────
async function callClaude(messages, maxTokens = 1500) {
  const res = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      model: "claude-sonnet-4-20250514",
      max_tokens: maxTokens,
      messages,
    }),
  });
  if (!res.ok) throw new Error(`API ${res.status}`);
  const data = await res.json();
  return data.content
    .filter((b) => b.type === "text")
    .map((b) => b.text)
    .join("\n");
}

function parseClaudeJson(text) {
  let clean = text.trim()
    .replace(/^```(?:json)?\s*/im, "")
    .replace(/```\s*$/im, "")
    .trim();
  try {
    return JSON.parse(clean);
  } catch {
    const m = clean.match(/\{[\s\S]*\}/);
    if (m) try { return JSON.parse(m[0]); } catch {}
    throw new Error("No se pudo parsear la respuesta");
  }
}

// ─────────────────────────────────────────────────────────
// STATE
// ─────────────────────────────────────────────────────────
const INIT = { profile: null, pantry: [], historyRecipes: [], historyTickets: [] };

function reducer(state, action) {
  switch (action.type) {
    case "HYDRATE": return { ...state, ...action.payload };
    case "SET_PROFILE": return { ...state, profile: action.payload };
    case "MERGE_PANTRY": {
      const base = [...state.pantry];
      action.payload.forEach((ni) => {
        const idx = base.findIndex(
          (e) => e.name.toLowerCase().trim() === ni.name.toLowerCase().trim()
        );
        if (idx >= 0) {
          base[idx] = { ...base[idx], quantity: +(base[idx].quantity || 0) + +(ni.quantity || 1) };
        } else {
          base.push({ ...ni, id: `${Date.now()}-${Math.random()}` });
        }
      });
      return { ...state, pantry: base };
    }
    case "REMOVE_ITEM":
      return { ...state, pantry: state.pantry.filter((i) => i.id !== action.payload) };
    case "DEDUCT_PANTRY": {
      const updated = state.pantry
        .map((item) => {
          const u = action.payload.find(
            (x) => x.name.toLowerCase().trim() === item.name.toLowerCase().trim()
          );
          return u ? { ...item, quantity: Math.max(0, (item.quantity || 0) - (u.quantity || 0)) } : item;
        })
        .filter((i) => (i.quantity || 0) > 0);
      return { ...state, pantry: updated };
    }
    case "ADD_COOKED":
      return { ...state, historyRecipes: [action.payload, ...state.historyRecipes].slice(0, 30) };
    case "ADD_TICKET":
      return { ...state, historyTickets: [action.payload, ...state.historyTickets].slice(0, 30) };
    default: return state;
  }
}

// ─────────────────────────────────────────────────────────
// GLOBAL STYLES
// ─────────────────────────────────────────────────────────
const GLOBAL_CSS = `
  *, *::before, *::after { box-sizing: border-box; -webkit-tap-highlight-color: transparent; margin: 0; padding: 0; }
  html, body { font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', 'Helvetica Neue', sans-serif; background: ${C.bg}; }
  input, select, textarea, button { font-family: inherit; }
  ::-webkit-scrollbar { width: 0; height: 0; }
  @keyframes shimmer {
    0%   { background-position: -400px 0; }
    100% { background-position: 400px 0; }
  }
  @keyframes spin { to { transform: rotate(360deg); } }
  @keyframes slideUp  { from { opacity:0; transform:translateY(12px); } to { opacity:1; transform:translateY(0); } }
  @keyframes popIn    { from { opacity:0; transform:scale(0.95);      } to { opacity:1; transform:scale(1);    } }
  .slide-up  { animation: slideUp 0.25s ease both; }
  .pop-in    { animation: popIn   0.2s  ease both; }
`;

// ─────────────────────────────────────────────────────────
// CATEGORY METADATA
// ─────────────────────────────────────────────────────────
const CAT = {
  proteina:     { label: "Proteína",    color: C.terra500, bg: C.terra100, Icon: Zap     },
  carbohidrato: { label: "Carbos",      color: C.green700, bg: C.green100, Icon: Leaf    },
  verdura:      { label: "Verdura",     color: "#16A34A",  bg: "#DCFCE7",  Icon: Leaf    },
  fruta:        { label: "Fruta",       color: "#EA580C",  bg: "#FFEDD5",  Icon: Apple   },
  lacteo:       { label: "Lácteo",      color: "#2563EB",  bg: "#DBEAFE",  Icon: Droplets},
  grasa:        { label: "Grasa",       color: "#D97706",  bg: "#FEF3C7",  Icon: Flame   },
  otro:         { label: "Otro",        color: C.neu500,   bg: C.neu100,   Icon: Package },
};

// ─────────────────────────────────────────────────────────
// UTILITY COMPONENTS
// ─────────────────────────────────────────────────────────
function SkeletonLine({ h = 18, w = "100%", r = 8 }) {
  return (
    <div style={{
      height: h, width: w, borderRadius: r, flexShrink: 0,
      background: `linear-gradient(90deg, ${C.neu100} 25%, ${C.neu200} 50%, ${C.neu100} 75%)`,
      backgroundSize: "400px 100%",
      animation: "shimmer 1.4s infinite linear",
    }} />
  );
}

function LoadingPulse({ title }) {
  return (
    <div style={{ padding: "28px 20px" }}>
      <p style={{ fontSize: 14, fontWeight: 600, color: C.green700, textAlign: "center", marginBottom: 20 }}>
        {title}
      </p>
      <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        {[1, 0.75, 0.85].map((w, i) => (
          <div key={i} style={{
            background: C.white, borderRadius: 16, padding: "16px",
            border: `1px solid ${C.neu200}`, display: "flex", gap: 12, alignItems: "center",
          }}>
            <SkeletonLine h={44} w={44} r={12} />
            <div style={{ flex: 1, display: "flex", flexDirection: "column", gap: 8 }}>
              <SkeletonLine h={14} w={`${w * 100}%`} />
              <SkeletonLine h={11} w="50%" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function Toast({ type = "success", message, onClose }) {
  const isErr = type === "error";
  return (
    <div className="pop-in" style={{
      position: "fixed", top: 16, left: "50%", transform: "translateX(-50%)",
      zIndex: 999, maxWidth: 360, width: "calc(100% - 32px)",
      padding: "12px 16px", borderRadius: 14,
      background: isErr ? "#FEF2F2" : C.green50,
      border: `1px solid ${isErr ? "#FECACA" : C.green100}`,
      display: "flex", gap: 10, alignItems: "flex-start",
      boxShadow: `0 8px 24px rgba(0,0,0,0.12)`,
    }}>
      {isErr
        ? <AlertCircle size={16} color="#EF4444" style={{ flexShrink: 0, marginTop: 1 }} />
        : <CheckCircle size={16} color={C.green700} style={{ flexShrink: 0, marginTop: 1 }} />
      }
      <p style={{ flex: 1, fontSize: 13, color: isErr ? "#DC2626" : C.green800, lineHeight: 1.45, margin: 0 }}>
        {message}
      </p>
      {onClose && (
        <button onClick={onClose} style={{ background: "none", border: "none", cursor: "pointer", padding: 0, lineHeight: 1 }}>
          <X size={14} color={C.neu400} />
        </button>
      )}
    </div>
  );
}

// SVG Illustrations
const PantryIllustration = () => (
  <svg width="110" height="110" viewBox="0 0 110 110" fill="none">
    <circle cx="55" cy="55" r="48" fill={C.green50} />
    <rect x="27" y="40" width="56" height="40" rx="10" fill={C.green100} stroke={C.green300} strokeWidth="2" />
    <rect x="35" y="48" width="15" height="20" rx="5" fill={C.white} stroke={C.green300} strokeWidth="1.5" />
    <rect x="57" y="48" width="15" height="20" rx="5" fill={C.white} stroke={C.green300} strokeWidth="1.5" />
    <rect x="42" y="33" width="26" height="8" rx="4" fill={C.green300} />
    <circle cx="42.5" cy="58" r="3" fill={C.green500} />
    <circle cx="64.5" cy="58" r="3" fill={C.terra400} />
    <path d="M48 67 Q55 63 62 67" stroke={C.green500} strokeWidth="1.5" fill="none" strokeLinecap="round" />
  </svg>
);

const RecipesIllustration = () => (
  <svg width="110" height="110" viewBox="0 0 110 110" fill="none">
    <circle cx="55" cy="55" r="48" fill={C.terra50} />
    <ellipse cx="55" cy="70" rx="26" ry="17" fill={C.terra100} stroke={C.terra400} strokeWidth="2" />
    <rect x="43" y="50" width="24" height="6" rx="3" fill={C.terra400} />
    <path d="M41 50 Q55 38 69 50" stroke={C.terra500} strokeWidth="2.5" fill="none" strokeLinecap="round" />
    <circle cx="55" cy="70" r="8" fill={C.white} stroke={C.terra400} strokeWidth="1.5" />
    <path d="M51.5 70 L54 72.5 L59 67" stroke={C.terra500} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    <circle cx="40" cy="76" r="3" fill={C.terra100} stroke={C.terra400} strokeWidth="1.5" />
    <circle cx="70" cy="76" r="3" fill={C.terra100} stroke={C.terra400} strokeWidth="1.5" />
  </svg>
);

const HistoryIllustration = () => (
  <svg width="110" height="110" viewBox="0 0 110 110" fill="none">
    <circle cx="55" cy="55" r="48" fill={C.neu100} />
    <rect x="30" y="37" width="50" height="42" rx="9" fill={C.white} stroke={C.neu200} strokeWidth="2" />
    <rect x="41" y="30" width="8" height="12" rx="4" fill={C.green500} />
    <rect x="61" y="30" width="8" height="12" rx="4" fill={C.green500} />
    <rect x="38" y="53" width="34" height="3" rx="2" fill={C.neu200} />
    <rect x="38" y="62" width="26" height="3" rx="2" fill={C.neu200} />
    <rect x="38" y="71" width="18" height="3" rx="2" fill={C.neu200} />
  </svg>
);

function EmptyState({ svg, title, subtitle, onAction, actionLabel }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", padding: "48px 24px", textAlign: "center", gap: 14 }}>
      {svg}
      <h3 style={{ fontSize: 18, fontWeight: 700, color: C.neu900 }}>{title}</h3>
      {subtitle && <p style={{ fontSize: 14, color: C.neu500, lineHeight: 1.55, maxWidth: 270 }}>{subtitle}</p>}
      {onAction && (
        <button onClick={onAction} style={{
          marginTop: 8, padding: "12px 26px", borderRadius: 100, border: "none", cursor: "pointer",
          background: C.green800, color: C.white, fontSize: 14, fontWeight: 600,
          boxShadow: `0 4px 12px rgba(45,106,79,0.28)`,
        }}>
          {actionLabel}
        </button>
      )}
    </div>
  );
}

// ─────────────────────────────────────────────────────────
// STEPPER
// ─────────────────────────────────────────────────────────
function Stepper({ current, total, stepLabels }) {
  const pct = (current / (total - 1)) * 100;
  return (
    <div style={{ padding: "16px 24px 0" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
        <span style={{ fontSize: 12, fontWeight: 700, color: C.green700, letterSpacing: "0.06em", textTransform: "uppercase" }}>
          {stepLabels[current]}
        </span>
        <span style={{ fontSize: 12, color: C.neu400 }}>{current + 1} / {total}</span>
      </div>
      <div style={{ height: 4, background: C.green100, borderRadius: 100, overflow: "hidden" }}>
        <div style={{
          height: "100%", borderRadius: 100,
          width: `${Math.min(100, pct)}%`,
          background: `linear-gradient(90deg, ${C.green800}, ${C.green500})`,
          transition: "width 0.4s cubic-bezier(0.4,0,0.2,1)",
        }} />
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────
// TAB BAR
// ─────────────────────────────────────────────────────────
const TABS = [
  { id: "home",    label: "Inicio",   Icon: Home },
  { id: "pantry",  label: "Despensa", Icon: ShoppingBag },
  { id: "recipes", label: "Recetas",  Icon: ChefHat },
  { id: "profile", label: "Perfil",   Icon: User },
];

function TabBar({ active, onChange }) {
  return (
    <nav style={{
      position: "fixed", bottom: 0, left: "50%", transform: "translateX(-50%)",
      width: "100%", maxWidth: 900, zIndex: 100,
      background: "rgba(255,255,255,0.92)",
      backdropFilter: "blur(12px)",
      borderTop: `1px solid ${C.neu200}`,
      display: "flex",
      paddingBottom: "env(safe-area-inset-bottom, 8px)",
    }}>
      {TABS.map(({ id, label, Icon }) => {
        const on = active === id;
        return (
          <button key={id} onClick={() => onChange(id)} style={{
            flex: 1, display: "flex", flexDirection: "column", alignItems: "center",
            gap: 3, padding: "10px 0", background: "none", border: "none", cursor: "pointer",
          }}>
            <div style={{
              width: 38, height: 38, borderRadius: 12,
              background: on ? C.green100 : "transparent",
              display: "flex", alignItems: "center", justifyContent: "center",
              transition: "background 0.2s",
            }}>
              <Icon size={20} color={on ? C.green700 : C.neu400} strokeWidth={on ? 2.5 : 1.8} />
            </div>
            <span style={{ fontSize: 10, fontWeight: on ? 700 : 500, color: on ? C.green700 : C.neu400, letterSpacing: "0.01em" }}>
              {label}
            </span>
          </button>
        );
      })}
    </nav>
  );
}

// ─────────────────────────────────────────────────────────
// PANTRY CARD
// ─────────────────────────────────────────────────────────
function PantryCard({ item, onRemove }) {
  const meta = CAT[item.category] || CAT.otro;
  const { Icon } = meta;
  return (
    <div className="slide-up" style={{
      background: C.white, border: `1px solid ${C.neu200}`, borderRadius: 16,
      padding: "14px 16px", display: "flex", alignItems: "center", gap: 12,
      boxShadow: `0 1px 4px ${C.shadow}`,
    }}>
      <div style={{
        width: 46, height: 46, borderRadius: 13, background: meta.bg, flexShrink: 0,
        display: "flex", alignItems: "center", justifyContent: "center",
      }}>
        <Icon size={20} color={meta.color} />
      </div>
      <div style={{ flex: 1, minWidth: 0 }}>
        <p style={{ fontSize: 15, fontWeight: 600, color: C.neu900, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
          {item.name}
        </p>
        <div style={{ display: "flex", alignItems: "center", gap: 7, marginTop: 3 }}>
          <span style={{
            fontSize: 11, fontWeight: 700, padding: "2px 9px", borderRadius: 100,
            background: meta.bg, color: meta.color, letterSpacing: "0.02em",
          }}>
            {meta.label}
          </span>
          <span style={{ fontSize: 13, color: C.neu500 }}>{item.quantity} {item.unit}</span>
        </div>
      </div>
      <button onClick={onRemove} style={{
        width: 32, height: 32, borderRadius: 9,
        background: "#FEF2F2", border: "none", cursor: "pointer",
        display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0,
      }}>
        <Trash2 size={14} color="#EF4444" />
      </button>
    </div>
  );
}

// ─────────────────────────────────────────────────────────
// RECIPE CARD
// ─────────────────────────────────────────────────────────
function RecipeCard({ recipe, onCook }) {
  const [expanded, setExpanded] = useState(false);
  const [cooked, setCooked] = useState(false);
  const diffStyle = {
    "fácil": { bg: C.green100, color: C.green700 },
    "media": { bg: C.terra100, color: C.terra600 },
    "alta":  { bg: "#FEE2E2", color: "#DC2626"    },
  }[recipe.dificultad] || { bg: C.neu100, color: C.neu500 };

  const handleCook = () => {
    setCooked(true);
    setTimeout(() => onCook(recipe), 600);
  };

  return (
    <div className="slide-up" style={{
      background: C.white, borderRadius: 20, border: `1px solid ${C.neu200}`,
      boxShadow: `0 2px 10px ${C.shadow}`, overflow: "hidden", marginBottom: 16,
      opacity: cooked ? 0.5 : 1, transition: "opacity 0.4s ease",
    }}>
      {/* Header */}
      <div style={{ padding: "20px 20px 16px", background: `linear-gradient(140deg, ${C.green50} 0%, ${C.white} 60%)` }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 10 }}>
          <h3 style={{ fontSize: 17, fontWeight: 700, color: C.neu900, lineHeight: 1.3, flex: 1 }}>{recipe.titulo}</h3>
          <span style={{
            fontSize: 11, fontWeight: 700, padding: "4px 10px", borderRadius: 100, flexShrink: 0,
            background: diffStyle.bg, color: diffStyle.color, letterSpacing: "0.03em",
          }}>
            {recipe.dificultad}
          </span>
        </div>

        {/* Quick stats */}
        <div style={{ display: "flex", gap: 16, marginTop: 10 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 5 }}>
            <Clock size={13} color={C.neu400} />
            <span style={{ fontSize: 13, color: C.neu500 }}>{recipe.tiempo_min} min</span>
          </div>
          {recipe.macros?.kcal && (
            <div style={{ display: "flex", alignItems: "center", gap: 5 }}>
              <Flame size={13} color={C.terra400} />
              <span style={{ fontSize: 13, color: C.neu500 }}>{recipe.macros.kcal} kcal</span>
            </div>
          )}
        </div>

        {/* Macros pill row */}
        {recipe.macros && (
          <div style={{
            display: "flex", gap: 6, marginTop: 12,
            background: C.neu50, borderRadius: 12, padding: "10px 12px",
          }}>
            {[
              { label: "Prot.", val: recipe.macros.proteina_g, unit: "g", c: C.terra500 },
              { label: "Carbos", val: recipe.macros.carbos_g,   unit: "g", c: C.green700 },
              { label: "Grasas", val: recipe.macros.grasas_g,   unit: "g", c: C.terra400 },
            ].map((m) => (
              <div key={m.label} style={{ flex: 1, textAlign: "center" }}>
                <p style={{ fontSize: 16, fontWeight: 700, color: m.c }}>{m.val}{m.unit}</p>
                <p style={{ fontSize: 10, color: C.neu400, marginTop: 1 }}>{m.label}</p>
              </div>
            ))}
          </div>
        )}

        {/* Goal fit banner */}
        {recipe.encaje_objetivo && (
          <div style={{
            marginTop: 12, padding: "10px 13px", borderRadius: 11,
            background: C.green50, borderLeft: `3px solid ${C.green500}`,
          }}>
            <p style={{ fontSize: 12, color: C.green800, fontStyle: "italic", lineHeight: 1.45 }}>
              {recipe.encaje_objetivo}
            </p>
          </div>
        )}
      </div>

      {/* Expand toggle */}
      <button onClick={() => setExpanded((e) => !e)} style={{
        width: "100%", padding: "11px 20px", background: "none", border: "none",
        borderTop: `1px solid ${C.neu100}`, cursor: "pointer",
        display: "flex", alignItems: "center", justifyContent: "space-between",
        fontSize: 13, fontWeight: 600, color: C.green700,
      }}>
        <span>{expanded ? "Ocultar receta" : "Ver receta completa"}</span>
        <ChevronRight size={16} color={C.green700} style={{
          transition: "transform 0.2s", transform: expanded ? "rotate(90deg)" : "none",
        }} />
      </button>

      {/* Expanded body */}
      {expanded && (
        <div style={{ padding: "4px 20px 20px" }}>
          {recipe.ingredientes_usados?.length > 0 && (
            <div style={{ marginBottom: 16 }}>
              <p style={{ fontSize: 11, fontWeight: 700, color: C.neu500, letterSpacing: "0.06em", textTransform: "uppercase", marginBottom: 8 }}>
                Tienes en despensa
              </p>
              {recipe.ingredientes_usados.map((ing, i) => (
                <div key={i} style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 5 }}>
                  <Check size={13} color={C.green500} />
                  <span style={{ fontSize: 14, color: C.neu700 }}>{ing.name} — {ing.quantity} {ing.unit}</span>
                </div>
              ))}
            </div>
          )}

          {recipe.ingredientes_faltan?.length > 0 && (
            <div style={{ marginBottom: 16 }}>
              <p style={{ fontSize: 11, fontWeight: 700, color: C.terra600, letterSpacing: "0.06em", textTransform: "uppercase", marginBottom: 8 }}>
                Te falta comprar
              </p>
              {recipe.ingredientes_faltan.map((ing, i) => (
                <div key={i} style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 5 }}>
                  <X size={13} color={C.terra500} />
                  <span style={{ fontSize: 14, color: C.neu700 }}>{ing.name} — {ing.quantity} {ing.unit}</span>
                </div>
              ))}
            </div>
          )}

          {recipe.pasos?.length > 0 && (
            <div style={{ marginBottom: 20 }}>
              <p style={{ fontSize: 11, fontWeight: 700, color: C.neu500, letterSpacing: "0.06em", textTransform: "uppercase", marginBottom: 10 }}>
                Preparación
              </p>
              {recipe.pasos.map((paso, i) => (
                <div key={i} style={{ display: "flex", gap: 12, marginBottom: 11 }}>
                  <div style={{
                    width: 24, height: 24, borderRadius: "50%", flexShrink: 0,
                    background: C.green100, color: C.green700,
                    display: "flex", alignItems: "center", justifyContent: "center",
                    fontSize: 11, fontWeight: 700,
                  }}>
                    {i + 1}
                  </div>
                  <p style={{ fontSize: 14, color: C.neu700, lineHeight: 1.5 }}>{paso}</p>
                </div>
              ))}
            </div>
          )}

          <button onClick={handleCook} disabled={cooked} style={{
            width: "100%", padding: "14px", border: "none", borderRadius: 14, cursor: "pointer",
            background: cooked
              ? C.green300
              : `linear-gradient(135deg, ${C.green800}, ${C.green700})`,
            color: C.white, fontSize: 15, fontWeight: 700,
            boxShadow: cooked ? "none" : `0 4px 14px rgba(45,106,79,0.35)`,
            display: "flex", alignItems: "center", justifyContent: "center", gap: 8,
            transition: "all 0.3s ease",
          }}>
            {cooked ? <><Check size={16} /> ¡Marcada como cocinada!</> : "✓ Marcar como cocinada"}
          </button>
        </div>
      )}
    </div>
  );
}

// ─────────────────────────────────────────────────────────
// ONBOARDING
// ─────────────────────────────────────────────────────────
const STEP_LABELS = ["Bienvenida", "Tu cuerpo", "Actividad", "Entrenamiento", "Objetivo", "Restricciones"];
const TOTAL_STEPS = STEP_LABELS.length;

function OnboardingScreen({ onComplete }) {
  const [step, setStep] = useState(0);
  const [form, setForm] = useState({
    name: "", age: "", weight: "", height: "",
    activity: "", sleep: "", profession: "",
    trainType: "", trainFreq: "", trainDuration: "", trainTime: "",
    goals: [], goalText: "",
    restrictions: [],
  });
  const up = (key, val) => setForm((f) => ({ ...f, [key]: val }));

  const canAdvance = () => {
    if (step === 0) return form.name.trim().length > 0;
    if (step === 1) return form.age && form.weight && form.height;
    if (step === 2) return !!form.activity;
    if (step === 4) return form.goals.length > 0 || form.goalText.trim().length > 0;
    return true;
  };

  const Chip = ({ val, label, field, multi = false }) => {
    const arr = multi ? form[field] : null;
    const on = multi ? arr.includes(val) : form[field] === val;
    const toggle = multi
      ? () => up(field, on ? arr.filter((x) => x !== val) : [...arr, val])
      : () => up(field, val);
    return (
      <button onClick={toggle} style={{
        padding: "9px 18px", margin: "4px", borderRadius: 100, cursor: "pointer",
        border: `2px solid ${on ? C.green700 : C.neu200}`,
        background: on ? C.green700 : C.white,
        color: on ? C.white : C.neu700,
        fontSize: 14, fontWeight: 600, transition: "all 0.15s",
      }}>
        {label || val}
      </button>
    );
  };

  const Field = ({ label, placeholder, field, type = "text", suffix }) => (
    <div style={{ marginBottom: 16 }}>
      <label style={{ display: "block", fontSize: 13, fontWeight: 600, color: C.neu700, marginBottom: 7 }}>{label}</label>
      <div style={{ position: "relative" }}>
        <input type={type} value={form[field]} onChange={(e) => up(field, e.target.value)}
          placeholder={placeholder}
          style={{
            width: "100%", padding: suffix ? "13px 48px 13px 16px" : "13px 16px",
            border: `2px solid ${C.neu200}`, borderRadius: 13, fontSize: 15,
            color: C.neu900, background: C.white, outline: "none",
          }}
          onFocus={(e) => (e.target.style.borderColor = C.green500)}
          onBlur={(e) => (e.target.style.borderColor = C.neu200)}
        />
        {suffix && (
          <span style={{ position: "absolute", right: 16, top: "50%", transform: "translateY(-50%)", fontSize: 13, color: C.neu400 }}>
            {suffix}
          </span>
        )}
      </div>
    </div>
  );

  const steps = [
    /* 0 – Bienvenida */
    <div key={0}>
      <div style={{ textAlign: "center", marginBottom: 36 }}>
        <div style={{
          width: 84, height: 84, borderRadius: "50%", margin: "0 auto 20px",
          background: `linear-gradient(135deg, ${C.green800}, ${C.green500})`,
          display: "flex", alignItems: "center", justifyContent: "center",
          boxShadow: `0 8px 24px rgba(45,106,79,0.3)`,
        }}>
          <Leaf size={38} color={C.white} />
        </div>
        <h1 style={{ fontSize: 26, fontWeight: 800, color: C.neu900, lineHeight: 1.2 }}>
          Tu Coach de<br />Nutrición Personal
        </h1>
        <p style={{ fontSize: 15, color: C.neu500, marginTop: 10, lineHeight: 1.6, maxWidth: 300, margin: "10px auto 0" }}>
          En 2 minutos tendrás un asistente que conoce tu despensa y tus objetivos.
        </p>
      </div>
      <Field label="¿Cómo te llamas?" placeholder="Tu nombre" field="name" />
    </div>,

    /* 1 – Cuerpo */
    <div key={1}>
      <h2 style={{ fontSize: 22, fontWeight: 800, color: C.neu900, marginBottom: 6 }}>Tu cuerpo</h2>
      <p style={{ fontSize: 14, color: C.neu500, marginBottom: 24, lineHeight: 1.5 }}>
        Para calcular tus necesidades nutricionales exactas.
      </p>
      <Field label="Edad" placeholder="28" field="age" type="number" suffix="años" />
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
        <Field label="Peso" placeholder="70" field="weight" type="number" suffix="kg" />
        <Field label="Altura" placeholder="175" field="height" type="number" suffix="cm" />
      </div>
    </div>,

    /* 2 – Actividad */
    <div key={2}>
      <h2 style={{ fontSize: 22, fontWeight: 800, color: C.neu900, marginBottom: 6 }}>Estilo de vida</h2>
      <p style={{ fontSize: 14, color: C.neu500, marginBottom: 20, lineHeight: 1.5 }}>Cuéntanos cómo es tu día a día.</p>
      <p style={{ fontSize: 13, fontWeight: 600, color: C.neu700, marginBottom: 10 }}>Actividad diaria</p>
      <div style={{ marginBottom: 20 }}>
        {[["sedentario", "🪑 Sedentario"], ["ligero", "🚶 Ligero"], ["moderado", "🏃 Moderado"], ["intenso", "⚡ Intenso"]].map(([v, l]) => (
          <Chip key={v} val={v} label={l} field="activity" />
        ))}
      </div>
      <Field label="Horas de sueño" placeholder="7" field="sleep" type="number" suffix="h/noche" />
      <Field label="Profesión (opcional)" placeholder="Ej: programador, enfermera…" field="profession" />
    </div>,

    /* 3 – Entrenamiento */
    <div key={3}>
      <h2 style={{ fontSize: 22, fontWeight: 800, color: C.neu900, marginBottom: 6 }}>Entrenamiento</h2>
      <p style={{ fontSize: 14, color: C.neu500, marginBottom: 20, lineHeight: 1.5 }}>¿Cómo y cuándo entrenas? Opcional.</p>
      <p style={{ fontSize: 13, fontWeight: 600, color: C.neu700, marginBottom: 10 }}>Tipo</p>
      <div style={{ marginBottom: 20 }}>
        {["Fuerza", "Cardio", "Híbrido", "Deporte específico", "No entreno"].map((v) => (
          <Chip key={v} val={v} field="trainType" />
        ))}
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
        <Field label="Frecuencia" placeholder="4" field="trainFreq" type="number" suffix="días" />
        <Field label="Duración" placeholder="60" field="trainDuration" type="number" suffix="min" />
      </div>
      <p style={{ fontSize: 13, fontWeight: 600, color: C.neu700, marginBottom: 10 }}>Horario</p>
      <div>
        {["Mañana", "Mediodía", "Tarde", "Noche"].map((v) => (
          <Chip key={v} val={v} field="trainTime" />
        ))}
      </div>
    </div>,

    /* 4 – Objetivos */
    <div key={4}>
      <h2 style={{ fontSize: 22, fontWeight: 800, color: C.neu900, marginBottom: 6 }}>Tu objetivo</h2>
      <p style={{ fontSize: 14, color: C.neu500, marginBottom: 20, lineHeight: 1.5 }}>Elige el que más te represente. Puede ser más de uno.</p>
      {[
        ["perder_grasa",  "🔥 Perder grasa",    "Déficit controlado"],
        ["ganar_musculo", "💪 Ganar músculo",   "Superávit con proteína alta"],
        ["recomposicion", "⚖️ Recomposición",   "Grasa ↓, músculo ↑"],
        ["rendimiento",   "⚡ Rendimiento",      "Optimizar energía deportiva"],
        ["salud",         "💚 Salud general",   "Comer mejor sin obsesión"],
      ].map(([val, label, desc]) => {
        const on = form.goals.includes(val);
        return (
          <div key={val} onClick={() => up("goals", on ? form.goals.filter((x) => x !== val) : [...form.goals, val])}
            style={{
              display: "flex", alignItems: "center", gap: 14, padding: "13px 16px",
              marginBottom: 10, borderRadius: 14, cursor: "pointer",
              border: `2px solid ${on ? C.green700 : C.neu200}`,
              background: on ? C.green50 : C.white, transition: "all 0.15s",
            }}
          >
            <div style={{
              width: 22, height: 22, borderRadius: "50%", flexShrink: 0,
              border: `2px solid ${on ? C.green700 : C.neu300}`,
              background: on ? C.green700 : C.white,
              display: "flex", alignItems: "center", justifyContent: "center",
            }}>
              {on && <Check size={12} color={C.white} />}
            </div>
            <div>
              <p style={{ fontSize: 15, fontWeight: 600, color: C.neu900 }}>{label}</p>
              <p style={{ fontSize: 12, color: C.neu500 }}>{desc}</p>
            </div>
          </div>
        );
      })}
      <textarea value={form.goalText} onChange={(e) => up("goalText", e.target.value)}
        placeholder="¿Algo más que tu coach deba saber? (opcional)"
        rows={3}
        style={{
          width: "100%", padding: "12px 16px", border: `2px solid ${C.neu200}`,
          borderRadius: 13, fontSize: 14, color: C.neu900, lineHeight: 1.5,
          resize: "none", outline: "none", marginTop: 8,
        }}
        onFocus={(e) => (e.target.style.borderColor = C.green500)}
        onBlur={(e) => (e.target.style.borderColor = C.neu200)}
      />
    </div>,

    /* 5 – Restricciones */
    <div key={5}>
      <h2 style={{ fontSize: 22, fontWeight: 800, color: C.neu900, marginBottom: 6 }}>Restricciones</h2>
      <p style={{ fontSize: 14, color: C.neu500, marginBottom: 20, lineHeight: 1.5 }}>
        Selecciona todo lo que aplique.
      </p>
      <div>
        {["Sin gluten", "Sin lactosa", "Vegetariano", "Vegano", "Sin frutos secos",
          "Sin mariscos", "Sin huevo", "Sin cerdo", "Halal", "Sin picante"].map((r) => (
          <Chip key={r} val={r} field="restrictions" multi />
        ))}
      </div>
      <div style={{ marginTop: 24, padding: "16px", background: C.green50, borderRadius: 14 }}>
        <p style={{ fontSize: 13, color: C.green800, lineHeight: 1.5 }}>
          🌿 Tu coach guardará todo esto de forma local para personalizarte al máximo.
        </p>
      </div>
    </div>,
  ];

  return (
    <div style={{ minHeight: "100vh", background: C.bg, display: "flex", flexDirection: "column", maxWidth: 480, margin: "0 auto" }}>
      {step > 0 && <Stepper current={step} total={TOTAL_STEPS} stepLabels={STEP_LABELS} />}

      <div className="slide-up" key={step} style={{ flex: 1, padding: "28px 24px 20px", overflowY: "auto" }}>
        {steps[step]}
      </div>

      <div style={{
        padding: "16px 24px", paddingBottom: "max(24px, env(safe-area-inset-bottom))",
        borderTop: step > 0 ? `1px solid ${C.neu100}` : "none",
        display: "flex", gap: 12, background: C.bg,
      }}>
        {step > 0 && (
          <button onClick={() => setStep((s) => s - 1)} style={{
            padding: "14px 18px", borderRadius: 14, border: `2px solid ${C.neu200}`,
            background: C.white, color: C.neu700, cursor: "pointer",
            display: "flex", alignItems: "center",
          }}>
            <ChevronLeft size={18} />
          </button>
        )}
        <button
          onClick={() => step < TOTAL_STEPS - 1 ? setStep((s) => s + 1) : onComplete(form)}
          disabled={!canAdvance()}
          style={{
            flex: 1, padding: "14px", border: "none", borderRadius: 14, cursor: canAdvance() ? "pointer" : "not-allowed",
            background: canAdvance()
              ? `linear-gradient(135deg, ${C.green800}, ${C.green700})`
              : C.neu200,
            color: canAdvance() ? C.white : C.neu400,
            fontSize: 15, fontWeight: 700,
            boxShadow: canAdvance() ? `0 4px 14px rgba(45,106,79,0.35)` : "none",
            transition: "all 0.2s",
            display: "flex", alignItems: "center", justifyContent: "center", gap: 7,
          }}
        >
          {step === TOTAL_STEPS - 1 ? "¡Empezar!" : "Continuar"}
          {step < TOTAL_STEPS - 1 && <ChevronRight size={18} />}
        </button>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────
// HOME SCREEN
// ─────────────────────────────────────────────────────────
function HomeScreen({ state, dispatch, onTabChange }) {
  const { profile, pantry, historyTickets } = state;
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState(null);
  const fileRef = useRef();

  const showToast = (type, message) => {
    setToast({ type, message });
    setTimeout(() => setToast(null), 4000);
  };

  const greeting = () => {
    const h = new Date().getHours();
    if (h < 12) return "Buenos días";
    if (h < 20) return "Buenas tardes";
    return "Buenas noches";
  };

  const handleTicket = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);
    try {
      const b64 = await new Promise((res, rej) => {
        const reader = new FileReader();
        reader.onload = () => res(reader.result.split(",")[1]);
        reader.onerror = rej;
        reader.readAsDataURL(file);
      });
      const text = await callClaude([{
        role: "user",
        content: [
          { type: "image", source: { type: "base64", media_type: file.type || "image/jpeg", data: b64 } },
          { type: "text", text: `Analiza este ticket de compra. Extrae TODOS los productos alimenticios. Responde SOLO con JSON estricto sin markdown ni texto extra:\n{"items":[{"name":"Pechuga de pollo","quantity":1,"unit":"kg","category":"proteina|carbohidrato|verdura|fruta|lacteo|grasa|otro"}]}\nInfiere cantidad si no aparece (usa 1). Solo alimentos. Nombres en español.` },
        ],
      }]);
      const { items } = parseClaudeJson(text);
      if (!items?.length) throw new Error("No se encontraron productos en el ticket");
      dispatch({ type: "MERGE_PANTRY", payload: items });
      dispatch({ type: "ADD_TICKET", payload: {
        date: new Date().toISOString(), items: items.length,
        summary: items.slice(0, 3).map((i) => i.name).join(", "),
      }});
      showToast("success", `¡${items.length} productos añadidos a tu despensa! 🛒`);
    } catch (err) {
      showToast("error", err.message || "Error al procesar el ticket. Inténtalo de nuevo.");
    } finally {
      setLoading(false);
      e.target.value = "";
    }
  };

  const catCounts = pantry.reduce((a, i) => ({ ...a, [i.category]: (a[i.category] || 0) + 1 }), {});

  return (
    <div style={{ padding: "24px 20px", paddingBottom: 100 }}>
      {toast && <Toast type={toast.type} message={toast.message} onClose={() => setToast(null)} />}

      {/* Greeting */}
      <div style={{ marginBottom: 28 }}>
        <p style={{ fontSize: 12, fontWeight: 700, color: C.green700, letterSpacing: "0.07em", textTransform: "uppercase" }}>
          {greeting()}
        </p>
        <h1 style={{ fontSize: 28, fontWeight: 800, color: C.neu900, lineHeight: 1.1, marginTop: 3 }}>
          {profile?.name}
        </h1>
        {profile?.goals?.length > 0 && (
          <p style={{ fontSize: 13, color: C.neu500, marginTop: 5 }}>
            Objetivo: {profile.goals.map((g) => g.replace("_", " ")).join(" · ")}
          </p>
        )}
      </div>

      {/* Primary CTA */}
      <div
        onClick={() => !loading && fileRef.current?.click()}
        style={{
          background: `linear-gradient(135deg, ${C.green800} 0%, ${C.green700} 100%)`,
          borderRadius: 24, padding: "24px", marginBottom: 14,
          position: "relative", overflow: "hidden", cursor: "pointer",
          boxShadow: `0 8px 28px rgba(45,106,79,0.32)`,
          transition: "transform 0.15s",
        }}
        onMouseEnter={(e) => e.currentTarget.style.transform = "scale(1.01)"}
        onMouseLeave={(e) => e.currentTarget.style.transform = "scale(1)"}
      >
        <div style={{ position: "absolute", right: -16, top: -16, width: 120, height: 120, borderRadius: "50%", background: "rgba(255,255,255,0.07)" }} />
        <div style={{ position: "absolute", right: 24, bottom: -32, width: 80, height: 80, borderRadius: "50%", background: "rgba(255,255,255,0.05)" }} />
        {loading ? (
          <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
            <RefreshCw size={26} color={C.white} style={{ animation: "spin 1s linear infinite", flexShrink: 0 }} />
            <div>
              <p style={{ fontSize: 16, fontWeight: 700, color: C.white }}>Leyendo tu ticket…</p>
              <p style={{ fontSize: 13, color: "rgba(255,255,255,0.72)", marginTop: 2 }}>Claude está analizando los productos</p>
            </div>
          </div>
        ) : (
          <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
            <div style={{
              width: 54, height: 54, borderRadius: 17, flexShrink: 0,
              background: "rgba(255,255,255,0.18)",
              display: "flex", alignItems: "center", justifyContent: "center",
            }}>
              <Camera size={27} color={C.white} />
            </div>
            <div>
              <p style={{ fontSize: 17, fontWeight: 700, color: C.white }}>Subir ticket de compra</p>
              <p style={{ fontSize: 13, color: "rgba(255,255,255,0.72)", marginTop: 2 }}>
                Una foto → despensa actualizada al instante
              </p>
            </div>
          </div>
        )}
        <input ref={fileRef} type="file" accept="image/*" capture="environment" onChange={handleTicket} style={{ display: "none" }} />
      </div>

      {/* Secondary CTA */}
      <button onClick={() => onTabChange("recipes")} style={{
        width: "100%", padding: "18px 20px", background: C.white,
        border: `2px solid ${C.neu100}`, borderRadius: 18, cursor: "pointer",
        display: "flex", alignItems: "center", gap: 14,
        boxShadow: `0 2px 8px ${C.shadow}`, marginBottom: 24,
        transition: "border-color 0.15s",
      }}
        onMouseEnter={(e) => e.currentTarget.style.borderColor = C.green200}
        onMouseLeave={(e) => e.currentTarget.style.borderColor = C.neu100}
      >
        <div style={{ width: 50, height: 50, borderRadius: 15, background: C.terra50, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <ChefHat size={24} color={C.terra500} />
        </div>
        <div style={{ flex: 1, textAlign: "left" }}>
          <p style={{ fontSize: 15, fontWeight: 700, color: C.neu900 }}>¿Qué cocino hoy?</p>
          <p style={{ fontSize: 13, color: C.neu500, marginTop: 2 }}>
            {pantry.length > 0 ? `${pantry.length} ingredientes listos` : "Sube un ticket para empezar"}
          </p>
        </div>
        <ChevronRight size={18} color={C.neu300} />
      </button>

      {/* Pantry summary */}
      {pantry.length > 0 && (
        <div style={{ marginBottom: 24 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
            <h2 style={{ fontSize: 16, fontWeight: 700, color: C.neu900 }}>Tu despensa</h2>
            <button onClick={() => onTabChange("pantry")} style={{
              background: "none", border: "none", cursor: "pointer", fontSize: 13, fontWeight: 600, color: C.green700,
            }}>
              Ver todo →
            </button>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 10 }}>
            {Object.entries(catCounts).slice(0, 6).map(([cat, count]) => {
              const meta = CAT[cat] || CAT.otro;
              const { Icon } = meta;
              return (
                <div key={cat} style={{
                  background: C.white, borderRadius: 14, padding: "12px 10px",
                  textAlign: "center", border: `1px solid ${C.neu100}`,
                  boxShadow: `0 1px 4px ${C.shadow}`,
                }}>
                  <div style={{ width: 36, height: 36, borderRadius: 11, background: meta.bg, margin: "0 auto 6px", display: "flex", alignItems: "center", justifyContent: "center" }}>
                    <Icon size={17} color={meta.color} />
                  </div>
                  <p style={{ fontSize: 18, fontWeight: 700, color: C.neu900 }}>{count}</p>
                  <p style={{ fontSize: 10, color: C.neu400 }}>{meta.label}</p>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Recent tickets */}
      {historyTickets.length > 0 && (
        <div>
          <h2 style={{ fontSize: 16, fontWeight: 700, color: C.neu900, marginBottom: 12 }}>Compras recientes</h2>
          {historyTickets.slice(0, 3).map((t, i) => (
            <div key={i} style={{
              display: "flex", alignItems: "center", gap: 12, padding: "12px 16px",
              background: C.white, borderRadius: 14, marginBottom: 8, border: `1px solid ${C.neu100}`,
            }}>
              <div style={{ width: 36, height: 36, borderRadius: 10, background: C.green100, display: "flex", alignItems: "center", justifyContent: "center" }}>
                <ShoppingBag size={16} color={C.green700} />
              </div>
              <div style={{ flex: 1, minWidth: 0 }}>
                <p style={{ fontSize: 13, fontWeight: 600, color: C.neu900 }}>{t.items} productos añadidos</p>
                <p style={{ fontSize: 12, color: C.neu500, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{t.summary}</p>
              </div>
              <span style={{ fontSize: 11, color: C.neu400, flexShrink: 0 }}>
                {new Date(t.date).toLocaleDateString("es", { day: "numeric", month: "short" })}
              </span>
            </div>
          ))}
        </div>
      )}

      {/* Empty */}
      {pantry.length === 0 && !loading && (
        <div style={{ marginTop: 16 }}>
          <EmptyState
            svg={<PantryIllustration />}
            title="Despensa vacía"
            subtitle="Sube tu primer ticket de compra y deja que Claude analice los productos automáticamente."
            onAction={() => fileRef.current?.click()}
            actionLabel="Subir primer ticket"
          />
        </div>
      )}
    </div>
  );
}

// ─────────────────────────────────────────────────────────
// PANTRY SCREEN
// ─────────────────────────────────────────────────────────
function PantryScreen({ state, dispatch }) {
  const { pantry } = state;
  const [filter, setFilter] = useState("all");
  const [showAdd, setShowAdd] = useState(false);
  const [newItem, setNewItem] = useState({ name: "", quantity: "", unit: "ud", category: "otro" });
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState(null);
  const fileRef = useRef();

  const showToast = (type, message) => { setToast({ type, message }); setTimeout(() => setToast(null), 3500); };

  const filtered = filter === "all" ? pantry : pantry.filter((i) => i.category === filter);

  const handleTicket = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);
    try {
      const b64 = await new Promise((res, rej) => {
        const reader = new FileReader();
        reader.onload = () => res(reader.result.split(",")[1]);
        reader.onerror = rej;
        reader.readAsDataURL(file);
      });
      const text = await callClaude([{
        role: "user",
        content: [
          { type: "image", source: { type: "base64", media_type: file.type || "image/jpeg", data: b64 } },
          { type: "text", text: `Analiza este ticket. Solo JSON sin markdown:\n{"items":[{"name":"...","quantity":1,"unit":"ud","category":"proteina|carbohidrato|verdura|fruta|lacteo|grasa|otro"}]}` },
        ],
      }]);
      const { items } = parseClaudeJson(text);
      if (!items?.length) throw new Error("No se encontraron productos");
      dispatch({ type: "MERGE_PANTRY", payload: items });
      dispatch({ type: "ADD_TICKET", payload: { date: new Date().toISOString(), items: items.length, summary: items.slice(0, 3).map((i) => i.name).join(", ") } });
      showToast("success", `¡${items.length} productos añadidos!`);
    } catch (err) {
      showToast("error", err.message || "Error al procesar el ticket");
    } finally {
      setLoading(false);
      e.target.value = "";
    }
  };

  const handleAdd = () => {
    if (!newItem.name.trim()) return;
    dispatch({ type: "MERGE_PANTRY", payload: [{ ...newItem, id: `${Date.now()}`, quantity: parseFloat(newItem.quantity) || 1 }] });
    setNewItem({ name: "", quantity: "", unit: "ud", category: "otro" });
    setShowAdd(false);
  };

  return (
    <div style={{ padding: "24px 20px", paddingBottom: 100 }}>
      {toast && <Toast type={toast.type} message={toast.message} onClose={() => setToast(null)} />}

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
        <h1 style={{ fontSize: 24, fontWeight: 800, color: C.neu900 }}>Mi Despensa</h1>
        <div style={{ display: "flex", gap: 8 }}>
          <button onClick={() => fileRef.current?.click()} style={{
            width: 40, height: 40, borderRadius: 12, background: C.green100, border: "none", cursor: "pointer",
            display: "flex", alignItems: "center", justifyContent: "center",
          }}>
            {loading
              ? <RefreshCw size={17} color={C.green700} style={{ animation: "spin 1s linear infinite" }} />
              : <Camera size={17} color={C.green700} />
            }
          </button>
          <button onClick={() => setShowAdd((s) => !s)} style={{
            width: 40, height: 40, borderRadius: 12, background: C.green700, border: "none", cursor: "pointer",
            display: "flex", alignItems: "center", justifyContent: "center",
          }}>
            <Plus size={17} color={C.white} />
          </button>
        </div>
        <input ref={fileRef} type="file" accept="image/*" capture="environment" onChange={handleTicket} style={{ display: "none" }} />
      </div>

      {/* Add form */}
      {showAdd && (
        <div className="pop-in" style={{ background: C.white, borderRadius: 16, padding: 16, border: `1px solid ${C.neu100}`, boxShadow: `0 4px 14px ${C.shadow}`, marginBottom: 16 }}>
          <p style={{ fontSize: 15, fontWeight: 700, color: C.neu900, marginBottom: 12 }}>Añadir ingrediente</p>
          <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr 1fr", gap: 8, marginBottom: 10 }}>
            <input placeholder="Nombre" value={newItem.name} onChange={(e) => setNewItem((n) => ({ ...n, name: e.target.value }))}
              style={{ padding: "10px 12px", border: `2px solid ${C.neu200}`, borderRadius: 10, fontSize: 14, outline: "none" }} />
            <input placeholder="Cant." type="number" value={newItem.quantity} onChange={(e) => setNewItem((n) => ({ ...n, quantity: e.target.value }))}
              style={{ padding: "10px 12px", border: `2px solid ${C.neu200}`, borderRadius: 10, fontSize: 14, outline: "none" }} />
            <select value={newItem.unit} onChange={(e) => setNewItem((n) => ({ ...n, unit: e.target.value }))}
              style={{ padding: "10px 8px", border: `2px solid ${C.neu200}`, borderRadius: 10, fontSize: 13, outline: "none", background: C.white }}>
              {["ud", "kg", "g", "l", "ml", "pack"].map((u) => <option key={u}>{u}</option>)}
            </select>
          </div>
          <select value={newItem.category} onChange={(e) => setNewItem((n) => ({ ...n, category: e.target.value }))}
            style={{ width: "100%", padding: "10px 12px", border: `2px solid ${C.neu200}`, borderRadius: 10, fontSize: 14, outline: "none", background: C.white, marginBottom: 10 }}>
            {Object.entries(CAT).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
          </select>
          <div style={{ display: "flex", gap: 8 }}>
            <button onClick={() => setShowAdd(false)} style={{ flex: 1, padding: "10px", border: `2px solid ${C.neu200}`, borderRadius: 10, background: C.white, cursor: "pointer", fontSize: 14 }}>Cancelar</button>
            <button onClick={handleAdd} style={{ flex: 2, padding: "10px", border: "none", borderRadius: 10, background: C.green700, color: C.white, cursor: "pointer", fontSize: 14, fontWeight: 600 }}>Añadir</button>
          </div>
        </div>
      )}

      {/* Filter chips */}
      {pantry.length > 0 && (
        <div style={{ display: "flex", gap: 7, overflowX: "auto", paddingBottom: 4, marginBottom: 16 }}>
          {["all", ...Object.keys(CAT)].map((cat) => {
            const on = filter === cat;
            const label = cat === "all" ? `Todos (${pantry.length})` : CAT[cat].label;
            return (
              <button key={cat} onClick={() => setFilter(cat)} style={{
                padding: "7px 15px", borderRadius: 100, border: `1.5px solid ${on ? C.green700 : C.neu200}`,
                background: on ? C.green700 : C.white, color: on ? C.white : C.neu700,
                fontSize: 13, fontWeight: 600, cursor: "pointer", whiteSpace: "nowrap", flexShrink: 0, transition: "all 0.15s",
              }}>
                {label}
              </button>
            );
          })}
        </div>
      )}

      {filtered.length === 0 ? (
        <EmptyState
          svg={<PantryIllustration />}
          title={filter === "all" ? "Despensa vacía" : `Sin ${CAT[filter]?.label?.toLowerCase() || filter}`}
          subtitle="Sube un ticket o añade ingredientes manualmente."
          onAction={() => fileRef.current?.click()}
          actionLabel="Subir ticket"
        />
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
          {filtered.map((item) => (
            <PantryCard key={item.id} item={item} onRemove={() => dispatch({ type: "REMOVE_ITEM", payload: item.id })} />
          ))}
        </div>
      )}
    </div>
  );
}

// ─────────────────────────────────────────────────────────
// RECIPES SCREEN
// ─────────────────────────────────────────────────────────
function RecipesScreen({ state, dispatch }) {
  const { profile, pantry, historyRecipes } = state;
  const [recipes, setRecipes] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [view, setView] = useState("generate");

  const handleGenerate = async () => {
    if (!profile) { setError("Completa tu perfil primero."); return; }
    if (pantry.length === 0) { setError("Tu despensa está vacía. Sube un ticket primero."); return; }
    setLoading(true);
    setError(null);
    try {
      const profileTxt = `Nombre: ${profile.name}, ${profile.age} años, ${profile.weight}kg, ${profile.height}cm.
Actividad: ${profile.activity}. Sueño: ${profile.sleep}h. Profesión: ${profile.profession || "no indicada"}.
Entrenamiento: ${profile.trainType || "no indicado"}, ${profile.trainFreq || 0} días/sem, ${profile.trainDuration || 0}min, ${profile.trainTime || "sin horario fijo"}.
Objetivos: ${profile.goals?.join(", ") || "salud general"}. ${profile.goalText || ""}
Restricciones: ${profile.restrictions?.join(", ") || "ninguna"}.`;

      const pantryTxt = pantry.map((i) => `${i.name}: ${i.quantity} ${i.unit}`).join(", ");

      const text = await callClaude([{
        role: "user",
        content: `Eres un nutricionista experto. Genera 3 recetas personalizadas y variadas (ej: desayuno/almuerzo/cena).

PERFIL:
${profileTxt}

DESPENSA:
${pantryTxt}

Responde SOLO con JSON estricto sin markdown:
{"recetas":[{"titulo":"...","tiempo_min":20,"dificultad":"fácil|media|alta","macros":{"kcal":0,"proteina_g":0,"carbos_g":0,"grasas_g":0},"ingredientes_usados":[{"name":"...","quantity":0,"unit":"..."}],"ingredientes_faltan":[{"name":"...","quantity":0,"unit":"..."}],"pasos":["..."],"encaje_objetivo":"1 frase explicando por qué encaja."}]}

Prioriza ingredientes de la despensa. Adapta macros al perfil. Respeta restricciones.`,
      }], 2500);

      const { recetas } = parseClaudeJson(text);
      if (!recetas?.length) throw new Error("No se generaron recetas");
      setRecipes(recetas);
    } catch (err) {
      setError(err.message || "Error al generar recetas. Inténtalo de nuevo.");
    } finally {
      setLoading(false);
    }
  };

  const handleCook = (recipe) => {
    if (recipe.ingredientes_usados?.length > 0) dispatch({ type: "DEDUCT_PANTRY", payload: recipe.ingredientes_usados });
    dispatch({ type: "ADD_COOKED", payload: { ...recipe, cookedAt: new Date().toISOString() } });
    setRecipes((prev) => prev.filter((r) => r.titulo !== recipe.titulo));
  };

  return (
    <div style={{ padding: "24px 20px", paddingBottom: 100 }}>
      <h1 style={{ fontSize: 24, fontWeight: 800, color: C.neu900, marginBottom: 20 }}>Recetas</h1>

      {/* Segmented control */}
      <div style={{ display: "flex", background: C.neu100, borderRadius: 12, padding: 4, marginBottom: 24 }}>
        {[{ id: "generate", label: "Para mí" }, { id: "history", label: "Historial" }].map((t) => (
          <button key={t.id} onClick={() => setView(t.id)} style={{
            flex: 1, padding: "9px", border: "none", cursor: "pointer", borderRadius: 10,
            fontSize: 14, fontWeight: 600, transition: "all 0.2s",
            background: view === t.id ? C.white : "transparent",
            color: view === t.id ? C.neu900 : C.neu500,
            boxShadow: view === t.id ? `0 1px 4px ${C.shadow}` : "none",
          }}>
            {t.label}
          </button>
        ))}
      </div>

      {view === "generate" && (
        <>
          {!loading && recipes.length === 0 && (
            <div style={{ textAlign: "center", paddingTop: 16 }}>
              <RecipesIllustration />
              <h2 style={{ fontSize: 20, fontWeight: 700, color: C.neu900, margin: "16px 0 8px" }}>¿Qué cocino hoy?</h2>
              <p style={{ fontSize: 14, color: C.neu500, lineHeight: 1.55, maxWidth: 280, margin: "0 auto 24px" }}>
                {pantry.length > 0
                  ? `Claude analizará tus ${pantry.length} ingredientes y tu perfil para sugerirte 3 recetas perfectas.`
                  : "Sube un ticket de compra primero para que Claude conozca tu despensa."}
              </p>
              <button onClick={handleGenerate} disabled={pantry.length === 0} style={{
                padding: "16px 34px", borderRadius: 16, border: "none",
                cursor: pantry.length > 0 ? "pointer" : "not-allowed",
                background: pantry.length > 0
                  ? `linear-gradient(135deg, ${C.terra500}, ${C.terra400})`
                  : C.neu200,
                color: pantry.length > 0 ? C.white : C.neu400,
                fontSize: 16, fontWeight: 700,
                boxShadow: pantry.length > 0 ? `0 4px 18px rgba(231,111,81,0.4)` : "none",
              }}>
                Buscar recetas para mí
              </button>
            </div>
          )}

          {loading && <LoadingPulse title="Buscando recetas que encajen contigo…" />}

          {error && (
            <div style={{ padding: "14px 16px", borderRadius: 14, background: "#FEF2F2", border: "1px solid #FECACA", display: "flex", gap: 10, alignItems: "flex-start", marginBottom: 20 }}>
              <AlertCircle size={16} color="#EF4444" style={{ flexShrink: 0, marginTop: 1 }} />
              <p style={{ flex: 1, fontSize: 13, color: "#DC2626", lineHeight: 1.4 }}>{error}</p>
              <button onClick={handleGenerate} style={{ padding: "5px 11px", borderRadius: 8, border: "none", background: "#FEE2E2", color: "#DC2626", fontSize: 12, fontWeight: 600, cursor: "pointer" }}>
                Reintentar
              </button>
            </div>
          )}

          {recipes.length > 0 && (
            <>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
                <h2 style={{ fontSize: 16, fontWeight: 700, color: C.neu900 }}>{recipes.length} recetas para ti</h2>
                <button onClick={handleGenerate} style={{ background: "none", border: "none", cursor: "pointer", display: "flex", alignItems: "center", gap: 5, color: C.green700, fontSize: 13, fontWeight: 600 }}>
                  <RefreshCw size={13} /> Generar otras
                </button>
              </div>
              {recipes.map((r, i) => (
                <RecipeCard key={`${r.titulo}-${i}`} recipe={r} onCook={handleCook} />
              ))}
            </>
          )}
        </>
      )}

      {view === "history" && (
        historyRecipes.length === 0 ? (
          <EmptyState svg={<HistoryIllustration />} title="Sin recetas cocinadas" subtitle="Cuando marques una receta como cocinada aparecerá aquí." />
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {historyRecipes.map((r, i) => (
              <div key={i} style={{ background: C.white, borderRadius: 14, padding: "14px 16px", border: `1px solid ${C.neu100}`, display: "flex", alignItems: "center", gap: 14 }}>
                <div style={{ width: 44, height: 44, borderRadius: 12, background: C.green50, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
                  <ChefHat size={20} color={C.green700} />
                </div>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <p style={{ fontSize: 14, fontWeight: 600, color: C.neu900, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>{r.titulo}</p>
                  <p style={{ fontSize: 12, color: C.neu500, marginTop: 2 }}>{r.macros?.kcal} kcal · {r.tiempo_min} min</p>
                </div>
                <span style={{ fontSize: 11, color: C.neu400, flexShrink: 0 }}>
                  {new Date(r.cookedAt).toLocaleDateString("es", { day: "numeric", month: "short" })}
                </span>
              </div>
            ))}
          </div>
        )
      )}
    </div>
  );
}

// ─────────────────────────────────────────────────────────
// PROFILE SCREEN
// ─────────────────────────────────────────────────────────
function ProfileScreen({ state, dispatch }) {
  const { profile, pantry, historyRecipes, historyTickets } = state;

  const GOAL_LABELS = {
    perder_grasa: "🔥 Perder grasa", ganar_musculo: "💪 Ganar músculo",
    recomposicion: "⚖️ Recomposición", rendimiento: "⚡ Rendimiento", salud: "💚 Salud",
  };

  const actMult = { sedentario: 1.2, ligero: 1.375, moderado: 1.55, intenso: 1.725 };
  const bmr = profile ? Math.round((profile.weight * 10) + (profile.height * 6.25) - (profile.age * 5) + 5) : 0;
  const tdee = profile ? Math.round(bmr * (actMult[profile.activity] || 1.2)) : 0;

  const StatCard = ({ Icon, iconColor, iconBg, label, value, sub }) => (
    <div style={{ background: C.white, borderRadius: 16, padding: "14px 16px", border: `1px solid ${C.neu100}`, display: "flex", alignItems: "center", gap: 12 }}>
      <div style={{ width: 42, height: 42, borderRadius: 13, background: iconBg, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0 }}>
        <Icon size={18} color={iconColor} />
      </div>
      <div>
        <p style={{ fontSize: 12, color: C.neu500 }}>{label}</p>
        <p style={{ fontSize: 20, fontWeight: 700, color: C.neu900, marginTop: 1 }}>{value}</p>
        {sub && <p style={{ fontSize: 10, color: C.neu400 }}>{sub}</p>}
      </div>
    </div>
  );

  const InfoRow = ({ label, value, last }) => (
    <div style={{ display: "flex", justifyContent: "space-between", padding: "13px 16px", borderBottom: last ? "none" : `1px solid ${C.neu100}` }}>
      <span style={{ fontSize: 14, color: C.neu500 }}>{label}</span>
      <span style={{ fontSize: 14, fontWeight: 600, color: C.neu900 }}>{value}</span>
    </div>
  );

  const Section = ({ title, children }) => (
    <div style={{ marginBottom: 24 }}>
      <p style={{ fontSize: 11, fontWeight: 700, color: C.neu400, letterSpacing: "0.07em", textTransform: "uppercase", marginBottom: 10 }}>{title}</p>
      {children}
    </div>
  );

  return (
    <div style={{ padding: "24px 20px", paddingBottom: 100 }}>
      {/* Avatar + name */}
      <div style={{ display: "flex", alignItems: "center", gap: 16, marginBottom: 28 }}>
        <div style={{
          width: 66, height: 66, borderRadius: "50%",
          background: `linear-gradient(135deg, ${C.green800}, ${C.green500})`,
          display: "flex", alignItems: "center", justifyContent: "center",
          fontSize: 26, fontWeight: 800, color: C.white,
          boxShadow: `0 4px 14px rgba(45,106,79,0.28)`,
        }}>
          {profile?.name?.charAt(0)?.toUpperCase() || "?"}
        </div>
        <div>
          <h1 style={{ fontSize: 22, fontWeight: 800, color: C.neu900 }}>{profile?.name}</h1>
          {profile?.goals?.length > 0 && (
            <p style={{ fontSize: 13, color: C.neu500, marginTop: 3 }}>
              {profile.goals.map((g) => GOAL_LABELS[g] || g).join(" · ")}
            </p>
          )}
        </div>
      </div>

      {/* Activity stats */}
      <Section title="Mi actividad">
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
          <StatCard Icon={ShoppingBag} iconColor={C.green700} iconBg={C.green100} label="Tickets subidos" value={historyTickets.length} />
          <StatCard Icon={ChefHat} iconColor={C.terra500} iconBg={C.terra100} label="Recetas cocinadas" value={historyRecipes.length} />
          <StatCard Icon={Package} iconColor="#2563EB" iconBg="#DBEAFE" label="En despensa" value={pantry.length} sub="ingredientes" />
          {tdee > 0 && <StatCard Icon={Flame} iconColor={C.terra600} iconBg={C.terra100} label="TDEE estimado" value={tdee} sub="kcal/día" />}
        </div>
      </Section>

      {profile && (
        <>
          <Section title="Mi cuerpo">
            <div style={{ background: C.white, borderRadius: 16, border: `1px solid ${C.neu100}`, overflow: "hidden" }}>
              <InfoRow label="Edad" value={`${profile.age} años`} />
              <InfoRow label="Peso" value={`${profile.weight} kg`} />
              <InfoRow label="Altura" value={`${profile.height} cm`} />
              <InfoRow label="Actividad" value={profile.activity} />
              <InfoRow label="Sueño" value={`${profile.sleep} h/noche`} last />
            </div>
          </Section>

          {profile.trainType && (
            <Section title="Entrenamiento">
              <div style={{ background: C.white, borderRadius: 16, border: `1px solid ${C.neu100}`, overflow: "hidden" }}>
                <InfoRow label="Tipo" value={profile.trainType} />
                {profile.trainFreq && <InfoRow label="Frecuencia" value={`${profile.trainFreq} días/sem`} />}
                {profile.trainDuration && <InfoRow label="Duración" value={`${profile.trainDuration} min`} />}
                {profile.trainTime && <InfoRow label="Horario" value={profile.trainTime} last />}
              </div>
            </Section>
          )}

          {profile.restrictions?.length > 0 && (
            <Section title="Restricciones">
              <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                {profile.restrictions.map((r) => (
                  <span key={r} style={{ padding: "6px 14px", borderRadius: 100, background: C.terra100, color: C.terra600, fontSize: 13, fontWeight: 600 }}>
                    {r}
                  </span>
                ))}
              </div>
            </Section>
          )}
        </>
      )}

      <div style={{ paddingTop: 20, borderTop: `1px solid ${C.neu100}` }}>
        <button
          onClick={() => {
            if (window.confirm("¿Seguro? Se borrarán todos tus datos.")) {
              dispatch({ type: "HYDRATE", payload: { profile: null, pantry: [], historyRecipes: [], historyTickets: [] } });
              ["profile:user", "pantry:items", "history:recipes", "history:tickets"].forEach((k) => storageSet(k, null));
            }
          }}
          style={{ width: "100%", padding: "13px", border: `1.5px solid #FECACA`, borderRadius: 13, background: "#FEF2F2", color: "#EF4444", fontSize: 14, fontWeight: 600, cursor: "pointer" }}
        >
          Borrar todos mis datos
        </button>
      </div>
    </div>
  );
}

// ─────────────────────────────────────────────────────────
// APP ROOT
// ─────────────────────────────────────────────────────────
export default function App() {
  const [state, dispatch] = useReducer(reducer, INIT);
  const [tab, setTab] = useState("home");
  const [hydrated, setHydrated] = useState(false);

  // Hydrate from storage
  useEffect(() => {
    (async () => {
      try {
        const [profile, pantry, historyRecipes, historyTickets] = await Promise.all([
          storageGet("profile:user"),
          storageGet("pantry:items"),
          storageGet("history:recipes"),
          storageGet("history:tickets"),
        ]);
        dispatch({ type: "HYDRATE", payload: {
          profile: profile || null,
          pantry: Array.isArray(pantry) ? pantry : [],
          historyRecipes: Array.isArray(historyRecipes) ? historyRecipes : [],
          historyTickets: Array.isArray(historyTickets) ? historyTickets : [],
        }});
      } catch (e) {
        console.warn("Hydrate failed:", e);
      } finally {
        setHydrated(true);
      }
    })();
  }, []);

  // Persist on state changes
  useEffect(() => {
    if (!hydrated) return;
    Promise.all([
      storageSet("profile:user", state.profile),
      storageSet("pantry:items", state.pantry),
      storageSet("history:recipes", state.historyRecipes),
      storageSet("history:tickets", state.historyTickets),
    ]);
  }, [state, hydrated]);

  const handleOnboardingComplete = (form) => {
    dispatch({ type: "SET_PROFILE", payload: {
      name: form.name.trim(),
      age: parseInt(form.age) || 0,
      weight: parseFloat(form.weight) || 0,
      height: parseFloat(form.height) || 0,
      activity: form.activity,
      sleep: parseFloat(form.sleep) || 7,
      profession: form.profession,
      trainType: form.trainType,
      trainFreq: form.trainFreq,
      trainDuration: form.trainDuration,
      trainTime: form.trainTime,
      goals: form.goals,
      goalText: form.goalText,
      restrictions: form.restrictions,
    }});
  };

  if (!hydrated) {
    return (
      <>
        <style>{GLOBAL_CSS}</style>
        <div style={{ minHeight: "100vh", background: C.bg, display: "flex", alignItems: "center", justifyContent: "center" }}>
          <div style={{ textAlign: "center" }}>
            <div style={{
              width: 60, height: 60, borderRadius: "50%", margin: "0 auto 16px",
              background: `linear-gradient(135deg, ${C.green700}, ${C.green500})`,
              display: "flex", alignItems: "center", justifyContent: "center",
              animation: "spin 2s linear infinite",
            }}>
              <Leaf size={28} color={C.white} />
            </div>
            <p style={{ fontSize: 14, color: C.neu500 }}>Cargando tu perfil…</p>
          </div>
        </div>
      </>
    );
  }

  if (!state.profile) {
    return (
      <>
        <style>{GLOBAL_CSS}</style>
        <OnboardingScreen onComplete={handleOnboardingComplete} />
      </>
    );
  }

  const screens = {
    home:    <HomeScreen    state={state} dispatch={dispatch} onTabChange={setTab} />,
    pantry:  <PantryScreen  state={state} dispatch={dispatch} />,
    recipes: <RecipesScreen state={state} dispatch={dispatch} />,
    profile: <ProfileScreen state={state} dispatch={dispatch} />,
  };

  return (
    <>
      <style>{GLOBAL_CSS}</style>
      <div style={{ minHeight: "100vh", background: C.bg, maxWidth: 900, margin: "0 auto", position: "relative" }}>
        <div key={tab} className="slide-up">
          {screens[tab]}
        </div>
        <TabBar active={tab} onChange={setTab} />
      </div>
    </>
  );
}
