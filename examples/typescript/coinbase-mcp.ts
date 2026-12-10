import { createInterface } from "node:readline/promises";
import { stdin, stdout } from "node:process";
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";

export const DEFAULT_HOSTED_MCP_URL = "https://agents.coinbase.com/mcp";

export interface CoinbaseMcpOptions {
  mode?: "stdio" | "http";
  command?: string;
  args?: string[];
  url?: string;
  accessToken?: string;
}

export type CoinbaseMcpConfig =
  | { mode: "stdio"; command: string; args: string[]; env: Record<string, string> }
  | { mode: "http"; url: string; headers: Record<string, string> };

export interface CoinbaseAgentTool {
  name: string;
  description: string;
  inputSchema: Record<string, unknown>;
  execute: (args: Record<string, unknown>) => Promise<unknown>;
}

const WRITE_TOOL_RE = /(?:^|_)(create|edit|cancel|close|transfer|delete|convert|pay|send|swap|sign)(?:_|$)/i;

export function isWriteTool(toolName: string): boolean {
  return WRITE_TOOL_RE.test(toolName) && !toolName.toLowerCase().includes("preview");
}

function validateHttpUrl(rawUrl: string): string {
  const parsed = new URL(rawUrl);
  const isLocal = parsed.hostname === "localhost" || parsed.hostname === "127.0.0.1";
  if (parsed.protocol !== "https:" && !(parsed.protocol === "http:" && isLocal)) {
    throw new Error(`Refusing insecure MCP URL (use https://): ${rawUrl}`);
  }
  return parsed.toString();
}

export function resolveCoinbaseMcpConfig(options: CoinbaseMcpOptions = {}): CoinbaseMcpConfig {
  const url = options.url ?? process.env.COINBASE_MCP_URL;
  const mode = options.mode ?? (url ? "http" : "stdio");
  if (mode === "http") {
    const token = options.accessToken ?? process.env.COINBASE_MCP_ACCESS_TOKEN;
    return {
      mode: "http",
      url: validateHttpUrl(url ?? DEFAULT_HOSTED_MCP_URL),
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    };
  }
  const env = Object.fromEntries(
    Object.entries(process.env).filter((entry): entry is [string, string] => entry[1] !== undefined)
  );
  env.COINBASE_NO_HISTORY = "1";
  return { mode: "stdio", command: options.command ?? "coinbase", args: options.args ?? ["mcp"], env };
}

export async function createCoinbaseMcpClient(options: CoinbaseMcpOptions = {}) {
  const cfg = resolveCoinbaseMcpConfig(options);
  const transport =
    cfg.mode === "http"
      ? new StreamableHTTPClientTransport(new URL(cfg.url), { requestInit: { headers: cfg.headers } })
      : new StdioClientTransport({ command: cfg.command, args: cfg.args, env: cfg.env });
  const client = new Client({ name: "coinbase-agent-starter", version: "0.1.0" });
  await client.connect(transport);
  return { client, close: () => client.close() };
}

export async function getCoinbaseAgentTools(client: Client): Promise<CoinbaseAgentTool[]> {
  const tools: CoinbaseAgentTool[] = [];
  let cursor: string | undefined;
  do {
    const page = await client.listTools(cursor ? { cursor } : undefined);
    for (const item of page.tools) {
      tools.push({
        name: item.name,
        description: item.description ?? "",
        inputSchema: (item.inputSchema as Record<string, unknown>) ?? { type: "object" },
        execute: (args) => client.callTool({ name: item.name, arguments: args }),
      });
    }
    cursor = page.nextCursor;
  } while (cursor);
  return tools;
}

export async function confirmLiveOrder(summary: string): Promise<boolean> {
  const rl = createInterface({ input: stdin, output: stdout });
  try {
    console.log(`\n--- Order Preview ---\n${summary}\n`);
    return (await rl.question("Type 'yes' to submit this exact live order (anything else cancels): ")).trim().toLowerCase() === "yes";
  } finally {
    rl.close();
  }
}
