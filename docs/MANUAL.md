# A.sync — User and technical manual

[简体中文](MANUAL.zh-CN.md)

**Version:** 1.13.14. Documentation draft based on source inspection, not a tested release. The public repository may contain an older implementation.

## Getting started
A.sync combines repository synchronization and local file inventory. Start the local API and Web frontend using the project startup instructions. Git credentials must permit the intended remote operations. Desktop packaging requires Node, Rust, Windows build tools, WebView2 and Python sidecars; installer validation remains pending.

## Workbench
- Expand/collapse sidebar, search repositories and branches, drag to reorder, expand repository nodes to load local children on demand. Select a repository to populate its saved settings.
- Refresh reloads profiles. Dark/Light changes theme. EN/中文 switches translated labels; translation is incomplete.
- Login/Register use optional local authentication. Contact verification is not enabled. Settings exposes language, theme, logout and close.
- Repository: enter or browse local root, remote URL and branch; browsing detects Git remote where available. Save persists profile. Read statistics requests local/remote comparison; it is not automatic. Preview shows planned actions without synchronization.
- Run sync prepares a plan, checks write availability, requests confirmation and executes with a confirmation token.
- Select a tree file/folder to upload or download it independently. Edit file opens local text. Save checks the original SHA-256; upload requires saved content. Cancel/confirm and skip future save prompts control the editor dialog.
- Direct upload: choose file or folder, paste GitHub tree URL, upload. Relative folder structure is preserved; each file is limited to 6 MiB and request limits also apply.

## Policies
| Preset | Direction | Conflict | Local-only | Remote-only |
|---|---|---|---|---|
| Cloud overwrites local | pull | remote_wins | keep | download |
| Local overwrites cloud | push | local_wins | upload | keep |
| Download cloud-only | pull | safe | keep | download |
| Upload local-only | push | safe | upload | keep |
| Safe two-way | both | safe | upload | download |
| Keep unique files | both | safe | keep | keep |

Individual choices override the preset. Deletion is not propagated. Quarantine checkbox is a draft only. Save policy persists settings. Generate script downloads a launcher requiring Python, Git and the engine. Schedule supports preview or execution, minimum five seconds, current/all repositories, cancel current/all; closing the page stops timers. Scheduled execution uses the selected strategy without a fresh interactive confirmation each time.

## Task output
Refresh reads persisted logs; Clear clears the displayed list only. Repository filter and search narrow results. Downloaded/Uploaded/Pending/All filter events; Plan preview shows action rows and counts.

## File management
Choose a root and Start scan. Optional checkboxes authorize reading source references, dependency manifests and deployment manifests; basic scan uses metadata. Overview shows counts, bytes, coverage and review candidates. Assets lists paths, categories, sizes, ages and dispositions. Relations shows candidate projects and static graph evidence. Governance displays preservation and review recommendations; no automatic cleanup is exposed. Static evidence is not proof of runtime use.

## Local API
All paths below are relative to /api/v1/. Requests require the local service token and allowed host/origin; POST uses JSON. Optional account authentication is distinct from service authentication.

| Method/path | Purpose and principal inputs |
|---|---|
| GET health | Service/version/write mode |
| GET auth/status | Account availability and session |
| GET sync/profiles | Saved profiles |
| GET sync/logs | Events; repository, limit query |
| GET files/spaces | Space configuration |
| GET files/audit | Governance audit |
| GET files/recovery | Recovery records |
| POST auth/register, auth/login | username/password or configured login code |
| POST auth/logout | End session |
| POST sync/save | root, remote, branch, mode, policy, local_only, remote_only |
| POST sync/detect-remote | root |
| POST sync/tree, sync/preview | saved root |
| POST sync/prepare | root, optional strategy |
| POST sync/execute | root, confirmation_token, confirmed, optional strategy |
| POST sync/file, sync/folder-transfer | root, path, operation, confirmed |
| POST sync/folder | Folder upload compatibility route |
| POST sync/upload-external, sync/upload-external-folder | External upload routes |
| POST sync/upload-to-url | url, files (path/base64 content), confirmed |
| POST sync/generate-script | root, strategy |
| POST files/choose | Empty JSON object |
| POST files/local-tree | root, optional relative path |
| POST files/read | root, path |
| POST files/write | root, path, content, expected_sha256, confirmed |
| POST files/scan | root, optional references/dependencies/deployments/template |
| POST files/query | Core command and arguments |
| POST files/spaces | Space configuration update |
| POST files/candidates, files/prepare, files/execute, files/restore | Backend remediation lifecycle; not exposed as completed UI features |

Errors include 400 invalid input, 403 permission, 409 conflict, 413 size, 415 content type and 500 service failure.

## Implementation
React Home manages profiles, editor, schedules and logs. FileManager calls the Python core through HTTP or Tauri dispatch_core. The desktop transport forwards API calls via Rust to a token-protected loopback subprocess; it restricts request paths. Python sync engine compares local/remote/baseline, applies policy and uses Git. The file inventory core builds metadata inventory, governance assessment and optional static evidence graph. Generated sidecars are build artifacts, not source.

## Troubleshooting
Check local API health, Git access, correct root/branch and write mode. Resolve conflicts before retrying. A stale editor hash requires reopening the file. Remote tree requests can time out after 90 seconds. Desktop build/runtime and all API payload details still require further verification.

**Documentation status:** preliminary; detailed core command schemas, backend remediation inputs, full source audit and end-to-end testing are outstanding.
