# Hướng dẫn triển khai & kết nối ILVG Custom UI MCP Server với Copilot Studio

Tài liệu này bám theo chuẩn [Use MCP apps in Copilot Studio (Microsoft Copilot)](https://learn.microsoft.com/en-us/microsoft-copilot-studio/agents-experience/mcp-apps) và đặc tả `io.modelcontextprotocol/ui` (`2026-01-26`).

## 1. Lưu ý quan trọng về kênh hỗ trợ
Trong `settings.mcs.yml` của `ILVG agent` hiện đang bật **2 kênh**:
- `Microsoft365Copilot` → **HỖ TRỢ** MCP Apps.
- `MsTeams` → **KHÔNG HỖ TRỢ** MCP Apps (và Web Chat cũng không hỗ trợ). Ở Teams, agent tự fallback về nội dung text trả về trong `content[0].text`.

## 2. Chạy và kiểm tra local ngay trên máy
Server viết bằng Python stdlib (không cần `npm`, không cần `pip install`):

```powershell
cd "e:\New folder\ILVG agent\mcp-app-server"
python server.py --port 8765
```

Mở trình duyệt vào `http://127.0.0.1:8765/preview` để kiểm tra cả 5 MCP App với Mock Copilot Studio Host:
- Đổi Dark Mode / Light Mode (`ui/notifications/host-context-changed`)
- Đổi Inline / Fullscreen (`ui/request-display-mode`)
- Xem log JSON-RPC 2.0 real-time (`ui/initialize`, `ui/notifications/initialized`, `tools/call`, `ui/message`, `ui/update-model-context`, `ui/open-link`, `ui/notifications/size-changed`).

Kiểm tra sức khỏe server:
```powershell
Invoke-RestMethod http://127.0.0.1:8765/health
```

## 3. Deploy lên HTTPS public (bắt buộc với Copilot Studio)

### Cách A — Vercel (cùng hạ tầng với `Ticket Tools` hiện tại của bạn)
1. Đặt biến môi trường trên Vercel:
   - `MCP_API_KEY`: một chuỗi bí mật ngẫu nhiên mạnh.
2. Deploy thư mục `e:\New folder\ILVG agent\mcp-app-server`:
   ```powershell
   vercel --prod
   ```
   (Hoặc push thư mục này lên GitHub repo rồi import vào Vercel.)
3. Endpoint MCP sau deploy: `https://<ten-project>.vercel.app/mcp`.

### Cách B — Azure Container Apps / Docker
Đã có sẵn `Dockerfile` trong thư mục:
```powershell
docker build -t ilvg-mcp-app-server .
docker run -p 8080:8080 -e MCP_API_KEY="<your-key>" ilvg-mcp-app-server
```

## 4. Kết nối vào `ILVG agent` trong Microsoft Copilot Studio

### Bước 1: Tạo Custom Connector (Streamable HTTP)
1. Vào **Power Apps / Copilot Studio** → đúng environment **`vsf-copilot-demo`** (`10140e46-037a-ef2b-ae4b-bd781c9a5506`).
2. Chọn **Custom connectors** → **+ New custom connector** → **Import an OpenAPI file**.
3. Chọn file `copilot-studio/openapidefinition.json`.
4. Ở tab **General**, đổi **Host** từ `YOUR-MCP-HOST.vercel.app` thành domain HTTPS đã deploy (vd `ilvg-mcp-ui.vercel.app`).
5. Ở tab **Security**, giữ **API Key** (`Header`, tên `X-API-Key`) — khớp với `copilot-studio/connectionparameters.json`.
6. Kiểm tra Swagger editor có dòng `"x-ms-agentic-protocol": "mcp-streamable-1.0"` ở `paths./mcp.post`.
7. Nhấn **Create connector**.

*(Hoặc nếu tenant đã bật UI thêm trực tiếp MCP Server: vào **ILVG agent** → **Tools** → **+ Add tool** → **Model Context Protocol**, điền URL `https://<host>/mcp` và Auth **API Key** header `X-API-Key`.)*

### Bước 2: Gắn vào `ILVG agent`
1. Mở **ILVG agent** → bật **Generative orchestration** (nếu chưa bật).
2. Vào **Tools** → **+ Add tool** → tab **MCP** / chọn connector **ILVG Custom UI MCP Server**.
3. Tạo connection và nhập đúng giá trị `MCP_API_KEY`.
4. Xác nhận 5 tool UI xuất hiện (3 tool `visibility: ["app"]` chỉ phục vụ gọi từ bên trong iframe):
   - `ilvg_ticket_queue` → `ui://ilvg/ticket-queue.html`
   - `ilvg_permission_preview` → `ui://ilvg/permission-preview.html`
   - `ilvg_request_action_preview` → `ui://ilvg/request-action.html`
   - `ilvg_review_builder` → `ui://ilvg/review-builder.html`
   - `ilvg_status_dashboard` → `ui://ilvg/status-dashboard.html`

### Bước 3: Cập nhật Instructions
- Chép nội dung trong `copilot-studio/instructions-addon.md` vào cuối Instructions của `ILVG agent`, lưu và Publish (hoặc đồng bộ lại workspace trong VS Code Copilot Studio extension).

### Bước 4: Kiểm thử đúng tài liệu Microsoft
1. Mở **Copilot Studio preview chat** hoặc **Microsoft Copilot**.
2. Thử gõ:
   - `"Liệt kê danh sách ticket ILVG đang mở"` → kiểm tra thẻ `ilvg_ticket_queue` xuất hiện, thử lọc/chọn/mở link SDP.
   - `"Hiển thị bản xem trước phân quyền mẫu"` → kiểm tra thẻ `ilvg_permission_preview`.
   - `"Mở giao diện tạo biểu mẫu đánh giá QTNS"` → thử nhập và bấm **Kiểm tra & Xem trước** (test `tools/call` nội bộ).
3. Nếu tool trả text nhưng UI không hiện:
   - Kiểm tra `POST /mcp` với `resources/read` trả đúng `mimeType: "text/html;profile=mcp-app"` và HTML hợp lệ bắt đầu bằng `<!DOCTYPE html>`.
   - Kiểm tra không có domain ngoài bị chặn (server này đóng gói 100% inline CSS/JS, `connectDomains: []`, `resourceDomains: []`).

## 5. Bảo mật & Kiến trúc (UI-Bridge)
- MCP Server **KHÔNG** lưu trữ Cookie QTNS, mã CSRF, Zoho OAuth token hay X-API-Key của `Ticket Tools`.
- Mọi thao tác đọc/ghi dữ liệu thật vẫn đi qua các connector và Power Automate flow hiện có của `ILVG agent` (`ME SDP CLoud`, `ilvg-admin-connector-v2`, `Approval Review Agent`, `Phân quyền Workflow`, `Tao ky danh gia`, `Tao bieu mau`).
- Khi technician bấm **Xác nhận** trên UI, widget gửi lựa chọn qua `ui/message` + `ui/update-model-context` để agent thực thi sau xác nhận rõ ràng.
