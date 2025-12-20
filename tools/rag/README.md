# RAG Tools Modular Architecture

## 📋 概述

原始的 `rag.py` 文件超過 800 行，過於龐大且難以維護。本次重構將其拆分為功能清晰的模組化結構，提高代碼可讀性和可維護性。

## 📂 新的目錄結構

```
mcp_app/tools/
├── rag.py                 # 公共 API 入口（向後兼容）
├── rag_old.py            # 原始文件備份
└── rag/                  # 模組化實現
    ├── __init__.py       # 包初始化和導出
    ├── helpers.py        # 工具函數（80行）
    ├── user_context.py   # 用戶上下文解析（100行）
    ├── file_resolver.py  # 文件解析和查找（200行）
    ├── indexing.py       # 文檔索引管理（130行）
    ├── search.py         # 搜索和RAG問答（270行）
    ├── documents.py      # 文檔CRUD操作（330行）
    ├── web_scraping.py   # Web爬取功能（130行）
    └── registry.py       # 遺留註冊表操作（60行）
```

## 🔧 模組說明

### 1. `helpers.py` - 工具函數模組
**功能**：提供基礎工具函數
- `normalize_file_list()`: 標準化文件列表
- `basename()`: 提取文件名
- `norm_name()`: Unicode 標準化文件名

**職責**：底層字符串和路徑處理

---

### 2. `user_context.py` - 用戶上下文模組
**功能**：處理用戶身份識別和上下文
- `parse_user_id_from_text()`: 從消息中解析 user_id
- `get_user_id()`: 從請求上下文獲取 user_id
- `effective_user_id()`: 多源 user_id 解析（優先級邏輯）

**職責**：用戶隔離和安全性

---

### 3. `file_resolver.py` - 文件解析模組
**功能**：文件定位和名稱解析
- `resolve_file_names_to_paths()`: 以檔名（basename）在 `DOCUMENTS_DIR/chat_{chat_id}` 內解析成實際檔案路徑

**職責**：檔名解析（僅檔名、僅磁碟、無資料庫、無 fallback）

---

### 4. `indexing.py` - 索引管理模組
**功能**：向量數據庫索引管理
- `ensure_user_documents_indexed()`: 延遲索引（防止重啟後警告）

**職責**：自動化索引維護

---

### 5. `search.py` - 搜索和問答模組
**功能**：RAG 核心功能
- `doc_search()`: 向量相似度搜索
- `rag_answer()`: 基於檢索的問答生成

**職責**：用戶隔離的語義搜索和答案生成

---

### 6. `documents.py` - 文檔管理模組
**功能**：文檔 CRUD 操作
- `add_document()`: 添加單個文檔
- `add_directory()`: 批量添加目錄
- `list_documents()`: 列出用戶文檔
- `remove_document()`: 刪除文檔
- `rebuild_index()`: 重建索引
- `rebuild_user_index_preserving_docs()`: 保留文檔的重建
- `reindex_selected_documents()`: 選擇性重新索引
- `rag_status()`: 獲取系統狀態

**職責**：完整的文檔生命週期管理

---

### 7. `web_scraping.py` - Web 爬取模組
**功能**：網頁內容索引
- `add_url()`: 單個 URL 索引
- `add_crawl()`: 網站爬取索引

**職責**：外部內容獲取和索引

---

### 8. `registry.py` - 註冊表操作（遺留）
**功能**：文檔註冊表的導入/導出
- `export_registry()`: 導出文檔註冊表
- `import_registry()`: 導入註冊表（待實現）

**職責**：數據遷移和備份（標記為 deprecated）

---

## 🔄 向後兼容性

`mcp_app/tools/rag.py` 保留為公共 API 入口，重新導出所有函數：

```python
from mcp_app.tools.rag import doc_search, rag_answer  # ✅ 仍然有效
```

**推薦的新導入方式**：
```python
from mcp_app.tools.rag.search import doc_search, rag_answer
from mcp_app.tools.rag.documents import add_document, list_documents
```

## 📊 改進總結

| 指標 | 重構前 | 重構後 | 改進 |
|------|--------|--------|------|
| **主文件行數** | 850+ 行 | 55 行 | ⬇️ 93% |
| **模組數量** | 1 個 | 8 個 | 更清晰的職責分離 |
| **最大模組行數** | N/A | 330 行 | 更易於閱讀 |
| **向後兼容性** | N/A | ✅ 100% | 無破壞性變更 |

## 🎯 設計原則

1. **單一職責原則**：每個模組專注於一個功能領域
2. **低耦合高內聚**：模組間依賴關係清晰
3. **用戶隔離優先**：所有操作強制用戶隔離
4. **向後兼容**：保持現有 API 不變

## 🧪 測試建議

重構後需要測試的關鍵功能：
- ✅ 文檔添加和搜索
- ✅ 用戶上下文注入
- ✅ 文件名稱解析（顯示名稱 ↔ UUID）
- ✅ Web 爬取功能
- ✅ 索引重建

## 📝 未來改進方向

1. **類型提示增強**：為所有函數添加完整的類型註解
2. **單元測試**：為每個模組創建測試用例
3. **異步優化**：將同步數據庫查詢改為異步
4. **配置分離**：將硬編碼常量移到配置文件
5. **錯誤處理**：統一的異常處理策略

---

**重構完成時間**: 2025-11-19
**原始文件備份**: `mcp_app/tools/rag_old.py`
