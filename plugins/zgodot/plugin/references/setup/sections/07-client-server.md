# Section 07 — Client/Server Flow

## Detect hints

```
Grep "WebSocketClient\|TCPClient\|PacketPeer\|StreamPeerTCP" → connection type
Grep "class_name.*Send\|extends SendPacket"   → send packet classes
Grep "class_name.*Recv\|extends RecvPacket"   → recv packet classes
Grep "NetworkService.subscribe("              → typed subscribe pattern (modern)
Grep "NetworkService.send_packet("            → send calls
Grep "unsubscribe_all("                       → cleanup pattern
Grep "cmd_id\s*=\s*CmdDefine\."              → command IDs — đọc CmdDefine file
Grep "wss://\|ws://\|connect_to_host"        → server URL hints
Glob client/**/packets/*.gd                  → đọc 2–3 packet files
Glob client/**/frameworks/network/*.gd       → base classes: SendPacket, RecvPacket, PacketBuffer
```

## Infer from code

- Connection type → `StreamPeerTCP` = TCP, `WebSocketClient` = WebSocket, hoặc hybrid (native/Web)
- Packet pattern → `extends SendPacket` / `extends RecvPacket` hay raw bytes?
- Subscribe style → `NetworkService.subscribe()` (typed) hay `packet_received` signal (legacy)?
- Auth → tìm login packet, session token constant, `ReconnectService`
- Error codes → tìm `ErrorCode` enum hoặc `error_code` constant file
- Timeout → `RECV_TIMEOUT`, `PING_INTERVAL` constants trong NetworkService
- Controller IDs → `SYSTEM_CONTROLLER_ID`, `EXTENSION_CONTROLLER_ID` nếu có phân tầng

## Questions

1. Server architecture: 1 server duy nhất hay nhiều servers (game server, lobby server...)?
2. Auth flow: login → session token → reconnect khi mất kết nối hoạt động thế nào?
3. Timeout policy: bao lâu thì timeout 1 request? có retry không?
4. Có bất kỳ flow đặc biệt nào (heartbeat, reconnect auto)?

## Proposal template

Đề xuất section trong `docs/designs/architecture.md`. Đọc template tại:
`references/setup/templates/client-server-flow.md`

Điền vào:
- Topology diagram (client → server(s))
- Full request/response lifecycle
- Auth flow
- Error handling + timeout policy
- Packet naming từ CmdDefine thực tế

## Write target

`docs/designs/architecture.md` — section `## Client/Server Flow`
