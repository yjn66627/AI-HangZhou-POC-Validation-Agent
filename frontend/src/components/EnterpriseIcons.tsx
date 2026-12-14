import brandLogoPng from "../assets/brand-logo.png";
import deepseekSvg from "../assets/vendor-logos/deepseek.svg";
import doubaoPng from "../assets/vendor-logos/doubao.png";
import kimiSvg from "../assets/vendor-logos/kimi.svg";
import zhipuSvg from "../assets/vendor-logos/zhipu.svg";
import qwenSvg from "../assets/vendor-logos/qwen.svg";
import openaiSvg from "../assets/vendor-logos/openai.svg";
import geminiSvg from "../assets/vendor-logos/gemini.svg";
import claudeSvg from "../assets/vendor-logos/claude.svg";
import minimaxSvg from "../assets/vendor-logos/minimax.svg";
import siliconcloudSvg from "../assets/vendor-logos/siliconcloud.svg";
import ollamaSvg from "../assets/vendor-logos/ollama.svg";

interface IconProps {
  size?: number;
}

const BUNDLED_OFFICIAL_LOGOS: Record<string, string> = {
  "/vendor-logos/deepseek.svg": deepseekSvg,
  "/vendor-logos/deepseek.png": deepseekSvg,
  "/vendor-logos/doubao.png": doubaoPng,
  "/vendor-logos/doubao.svg": doubaoPng,
  "/vendor-logos/kimi.svg": kimiSvg,
  "/vendor-logos/kimi.png": kimiSvg,
  "/vendor-logos/zhipu.svg": zhipuSvg,
  "/vendor-logos/zhipu.png": zhipuSvg,
  "/vendor-logos/qwen.svg": qwenSvg,
  "/vendor-logos/qwen.png": qwenSvg,
  "/vendor-logos/openai.svg": openaiSvg,
  "/vendor-logos/gemini.svg": geminiSvg,
  "/vendor-logos/claude.svg": claudeSvg,
  "/vendor-logos/minimax.svg": minimaxSvg,
  "/vendor-logos/siliconcloud.svg": siliconcloudSvg,
  "/vendor-logos/ollama.svg": ollamaSvg,
};

export function BrandLogo({ size = 36 }: IconProps) {
  return (
    <img
      src={brandLogoPng}
      alt="AI POC验证与技术决策智能体"
      width={size}
      height={size}
      draggable={false}
      style={{
        width: size,
        height: size,
        display: "block",
        objectFit: "contain",
        borderRadius: Math.round(size * 0.22),
        flexShrink: 0,
      }}
    />
  );
}

export const IsometricCubeLogo = BrandLogo;

export function CheckCircleEmeraldIcon({ size = 15 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <circle cx="8" cy="8" r="6.3" stroke="#34D399" strokeWidth="1.5" />
      <path d="M5.2 8.2L7.1 10.1L10.9 6.1" stroke="#34D399" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function DatabaseIcon({ size = 15 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <ellipse cx="8" cy="3.7" rx="4.8" ry="1.9" stroke="currentColor" strokeWidth="1.4" />
      <path d="M3.2 3.7V12.1C3.2 13.2 5.3 14 8 14C10.7 14 12.8 13.2 12.8 12.1V3.7" stroke="currentColor" strokeWidth="1.4" />
      <path d="M3.2 7.9C3.2 9 5.3 9.8 8 9.8C10.7 9.8 12.8 9 12.8 7.9" stroke="currentColor" strokeWidth="1.4" />
    </svg>
  );
}

export function ShareBoxIcon({ size = 15 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M3 9.5V12.5C3 13.1 3.4 13.5 4 13.5H12C12.6 13.5 13 13.1 13 12.5V9.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
      <path d="M8 10V2.8M8 2.8L5.3 5.5M8 2.8L10.7 5.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function BookOpenIcon({ size = 15 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M8 3.8C6.6 2.9 4.5 2.7 2.4 3.1V12.4C4.5 12 6.6 12.2 8 13.1C9.4 12.2 11.5 12 13.6 12.4V3.1C11.5 2.7 9.4 2.9 8 3.8Z" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
      <path d="M8 3.8V13.1" stroke="currentColor" strokeWidth="1.3" />
    </svg>
  );
}

export function StepDocIcon({ size = 16 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M4 2.2H9.8L12.5 4.9V13.3C12.5 13.7 12.2 14 11.8 14H4C3.6 14 3.3 13.7 3.3 13.3V2.9C3.3 2.5 3.6 2.2 4 2.2Z" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
      <path d="M5.5 6.5H10.3M5.5 9H10.3M5.5 11.4H8.5" stroke="currentColor" strokeWidth="1.3" strokeLinecap="round" />
    </svg>
  );
}

export function StepKeyIcon({ size = 16 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <circle cx="5.6" cy="10.2" r="3.1" stroke="currentColor" strokeWidth="1.4" />
      <path d="M7.9 7.9L13.2 2.6M11.2 4.6L12.8 6.2M12.7 3.1L14.1 4.5" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  );
}

export function StepFlaskIcon({ size = 17 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 18 18" fill="none" aria-hidden="true">
      <path d="M6.5 2.5H11.5M7.4 2.5V6.6L3.6 13.3C3.1 14.2 3.8 15.3 4.8 15.3H13.2C14.2 15.3 14.9 14.2 14.4 13.3L10.6 6.6V2.5" stroke="currentColor" strokeWidth="1.55" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M5.3 11.2H12.7" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  );
}

export function HeroFlaskIcon({ size = 26 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path d="M8.5 3H15.5M9.8 3V8.6L4.8 17.4C4.1 18.7 5 20.3 6.5 20.3H17.5C19 20.3 19.9 18.7 19.2 17.4L14.2 8.6V3" stroke="#FFFFFF" strokeWidth="1.9" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M6.7 14.8H17.3L18.4 16.9C18.8 17.7 18.2 18.7 17.3 18.7H6.7C5.8 18.7 5.2 17.7 5.6 16.9L6.7 14.8Z" fill="#FFFFFF" fillOpacity="0.88" />
    </svg>
  );
}

export function StepChartIcon({ size = 16 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M2.5 13.5H13.8" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
      <rect x="3.8" y="8" width="2" height="5.5" rx="0.6" stroke="currentColor" strokeWidth="1.3" />
      <rect x="7.3" y="4.8" width="2" height="8.7" rx="0.6" stroke="currentColor" strokeWidth="1.3" />
      <rect x="10.8" y="6.4" width="2" height="7.1" rx="0.6" stroke="currentColor" strokeWidth="1.3" />
    </svg>
  );
}

export function InfoHintIcon({ size = 14 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <circle cx="8" cy="8" r="6.2" stroke="#64748B" strokeWidth="1.3" />
      <path d="M8 7.2V11.1" stroke="#64748B" strokeWidth="1.4" strokeLinecap="round" />
      <circle cx="8" cy="4.8" r="0.8" fill="#64748B" />
    </svg>
  );
}

export function FilledWarnInfoIcon({ size = 18 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 18 18" fill="none" aria-hidden="true">
      <circle cx="9" cy="9" r="7.5" fill="#F59E0B" />
      <path d="M9 8.1V12.6" stroke="#1E1B18" strokeWidth="1.8" strokeLinecap="round" />
      <circle cx="9" cy="5.4" r="1" fill="#1E1B18" />
    </svg>
  );
}

export function CheckMarkIcon({ size = 12 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 14 14" fill="none" aria-hidden="true">
      <path d="M2.8 7.3L5.6 10.1L11.2 4.2" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function PlaySolidIcon({ size = 15 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M4.2 2.8L13 8L4.2 13.2V2.8Z" fill="currentColor" />
    </svg>
  );
}

export function RefreshIcon({ size = 16 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M13.2 8A5.2 5.2 0 1 1 11.7 4.3M13.2 2.8V5.7H10.3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function PlusCircleIcon({ size = 18 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 18 18" fill="none" aria-hidden="true">
      <circle cx="9" cy="9" r="7.2" stroke="currentColor" strokeWidth="1.6" />
      <path d="M9 5.5V12.5M5.5 9H12.5" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
    </svg>
  );
}

export function SearchSparkIcon({ size = 16 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <circle cx="7.2" cy="7.2" r="4.8" stroke="currentColor" strokeWidth="1.5" />
      <path d="M10.8 10.8L13.8 13.8" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}

export function ShieldLockIcon({ size = 15 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M8 1.8L13 3.8V7.6C13 10.9 10.9 13.4 8 14.3C5.1 13.4 3 10.9 3 7.6V3.8L8 1.8Z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M6.2 8.1L7.5 9.4L10 6.7" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function UploadCloudIcon({ size = 18 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path d="M6.5 14.5H5.2C3.4 14.5 2 13.1 2 11.3C2 9.7 3.2 8.3 4.8 8.1C5.4 5.5 7.7 3.6 10.4 3.6C13.6 3.6 16.2 6.2 16.2 9.4C17.3 9.8 18 10.9 18 12.1C18 13.5 16.9 14.5 15.5 14.5H13.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
      <path d="M10 16.5V9.8M10 9.8L7.6 12.2M10 9.8L12.4 12.2" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function DownloadReportIcon({ size = 15 }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M8 2.5V10.2M8 10.2L5.3 7.5M8 10.2L10.7 7.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M3 12.8H13" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

/**
 * Official Vendor Brand Logo Renderer:
 * - Strictly uses verified official brand logos (bundled or locally cached).
 * - Never renders hand-drawn approximate icons for AI vendors.
 * - For unverified custom providers without an official logo, displays an honest neutral monogram tile marked "待确认".
 */
export function OfficialVendorLogo({
  logoUrl,
  brandName,
  isSynthetic = false,
  size = 34,
}: {
  logoUrl?: string | null;
  brandName: string;
  isSynthetic?: boolean;
  size?: number;
}) {
  if (isSynthetic) {
    return (
      <span
        style={{
          width: size,
          height: size,
          borderRadius: 9,
          background: "#EFF6FF",
          border: "1px solid #BFDBFE",
          display: "inline-flex",
          alignItems: "center",
          justifyContent: "center",
          flexShrink: 0,
        }}
      >
        <svg width={Math.round(size * 0.68)} height={Math.round(size * 0.68)} viewBox="0 0 32 32" fill="none" aria-hidden="true">
          <path d="M16 5L27 10.5L16 16L5 10.5L16 5Z" stroke="#1D5BD6" strokeWidth="2.2" strokeLinejoin="round" fill="#DBEAFE" />
          <path d="M5 16L16 21.5L27 16" stroke="#1D5BD6" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
          <path d="M5 21.5L16 27L27 21.5" stroke="#1D5BD6" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </span>
    );
  }

  const cleanUrl = (logoUrl || "").trim();
  const resolvedSrc = BUNDLED_OFFICIAL_LOGOS[cleanUrl] || cleanUrl;

  if (resolvedSrc) {
    return (
      <span
        style={{
          width: size,
          height: size,
          borderRadius: 9,
          background: "#FFFFFF",
          border: "1px solid #DCE4F0",
          boxShadow: "0 1px 2px rgba(15, 23, 42, 0.05)",
          display: "inline-flex",
          alignItems: "center",
          justifyContent: "center",
          padding: Math.max(4, Math.round(size * 0.14)),
          flexShrink: 0,
        }}
      >
        <img
          src={resolvedSrc}
          alt={`${brandName} 官方标识`}
          width={size - Math.max(8, Math.round(size * 0.28))}
          height={size - Math.max(8, Math.round(size * 0.28))}
          style={{ width: "100%", height: "100%", objectFit: "contain", display: "block" }}
        />
      </span>
    );
  }

  // Honest neutral placeholder when official logo is unverified / pending user confirmation
  const initial = (brandName || "?").trim().slice(0, 1).toUpperCase();
  return (
    <span
      title="官方图标待确认"
      style={{
        width: size,
        height: size,
        borderRadius: 9,
        background: "#F1F5F9",
        border: "1px dashed #94A3B8",
        color: "#475569",
        fontSize: Math.max(12, Math.round(size * 0.42)),
        fontWeight: 700,
        display: "inline-flex",
        alignItems: "center",
        justifyContent: "center",
        flexShrink: 0,
      }}
    >
      {initial}
    </span>
  );
}
