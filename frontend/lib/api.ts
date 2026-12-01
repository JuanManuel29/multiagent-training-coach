import type {
  AgentErrorEvent,
  AgentProgressEvent,
  BriefingStateResponse,
  ResumeRequest,
} from "./types";
import { sanitizeBriefingResponse } from "./sanitizeCopy";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function getBriefing(date: string): Promise<BriefingStateResponse> {
  const res = await fetch(`${API_URL}/api/briefings/${date}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`Failed to load briefing for ${date}: ${res.status}`);
  return sanitizeBriefingResponse(await res.json());
}

export interface StreamHandlers {
  onAgentStarted?: (event: AgentProgressEvent) => void;
  onAgentFinished?: (event: AgentProgressEvent) => void;
  onAgentError?: (event: AgentErrorEvent) => void;
  onDone?: (state: BriefingStateResponse) => void;
  onError?: (message: string) => void;
}

/**
 * Consumes a text/event-stream response body, dispatching to the matching
 * handler for each `event:`/`data:` pair. POST-based SSE (the backend's run
 * and resume endpoints), so this can't use the browser's EventSource, which
 * only supports GET.
 */
async function consumeSse(res: Response, handlers: StreamHandlers): Promise<void> {
  if (!res.ok || !res.body) {
    handlers.onError?.(`Request failed: ${res.status}`);
    return;
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    let separatorIndex: number;
    while ((separatorIndex = buffer.indexOf("\n\n")) !== -1) {
      const rawEvent = buffer.slice(0, separatorIndex);
      buffer = buffer.slice(separatorIndex + 2);

      const eventLine = rawEvent.split("\n").find((line) => line.startsWith("event: "));
      const dataLine = rawEvent.split("\n").find((line) => line.startsWith("data: "));
      if (!eventLine || !dataLine) continue;

      const eventName = eventLine.slice("event: ".length);
      const data = JSON.parse(dataLine.slice("data: ".length));

      if (eventName === "agent_started") handlers.onAgentStarted?.(data as AgentProgressEvent);
      else if (eventName === "agent_finished") handlers.onAgentFinished?.(data as AgentProgressEvent);
      else if (eventName === "agent_error") handlers.onAgentError?.(data as AgentErrorEvent);
      else if (eventName === "done") handlers.onDone?.(sanitizeBriefingResponse(data as BriefingStateResponse));
      else if (eventName === "error") handlers.onError?.(data.message as string);
    }
  }
}

export async function runBriefing(date: string, handlers: StreamHandlers): Promise<void> {
  const res = await fetch(`${API_URL}/api/briefings/${date}/run`, { method: "POST" });
  await consumeSse(res, handlers);
}

export async function resumeBriefing(
  date: string,
  body: ResumeRequest,
  handlers: StreamHandlers
): Promise<void> {
  const res = await fetch(`${API_URL}/api/briefings/${date}/resume`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  await consumeSse(res, handlers);
}
