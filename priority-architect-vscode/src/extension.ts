import * as vscode from 'vscode';
import * as cp from 'child_process';
import * as path from 'path';
import * as fs from 'fs';

export function activate(context: vscode.ExtensionContext) {
    console.log('Priority Architect extension is now active!');

    let disposable = vscode.commands.registerCommand('priority-architect.planProject', async () => {
        const problemDescription = await vscode.window.showInputBox({
            prompt: 'Enter your project idea or problem description',
            placeHolder: 'e.g. Build a real-time crypto trading dashboard',
            ignoreFocusOut: true
        });

        if (!problemDescription) {
            return;
        }

        vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: "Priority Architect: Generating AI Plan...",
            cancellable: false
        }, async (progress) => {
            return new Promise<void>((resolve) => {
                const workspaceFolders = vscode.workspace.workspaceFolders;
                const outDir = path.join(__dirname, '..', 'out');
                if (!fs.existsSync(outDir)) { fs.mkdirSync(outDir, { recursive: true }); }
                const tempOutputFile = path.join(outDir, 'priority-architect-plan.json');

                const agentPath = path.resolve(__dirname, '..', 'priority_architect_backend.exe');
                const safeDesc = problemDescription.replace(/"/g, '\\"');
                // --llm flag enables Gemini AI mode (reads .env from exe dir)
                const command = `"${agentPath}" --problem "${safeDesc}" --output "${tempOutputFile}" --llm`;

                // Pass env vars so the bundled exe can find the keys
                const envPath = path.resolve(__dirname, '..', '.env');
                const childEnv = { ...process.env };
                if (fs.existsSync(envPath)) {
                    const envContent = fs.readFileSync(envPath, 'utf8');
                    envContent.split('\n').forEach(line => {
                        const trimmedLine = line.trim();
                        if (trimmedLine && !trimmedLine.startsWith('#')) {
                            const [key, ...rest] = trimmedLine.split('=');
                            if (key && rest.length) {
                                let val = rest.join('=').trim();
                                if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
                                    val = val.substring(1, val.length - 1);
                                }
                                childEnv[key.trim()] = val;
                            }
                        }
                    });
                }

                cp.exec(command, { env: childEnv, timeout: 60000 }, (error, stdout, stderr) => {
                    if (error) {
                        vscode.window.showErrorMessage(`Error generating plan: ${error.message}`);
                        console.error(stderr);
                        resolve();
                        return;
                    }

                    if (fs.existsSync(tempOutputFile)) {
                        try {
                            const planData = JSON.parse(fs.readFileSync(tempOutputFile, 'utf8'));
                            showWebView(planData, context);
                            generateMarkdownFile(planData, workspaceFolders ? workspaceFolders[0].uri.fsPath : outDir);
                            vscode.window.showInformationMessage('✅ Priority Architect: AI Plan generated!');
                            fs.unlinkSync(tempOutputFile);
                        } catch(e) {
                            vscode.window.showErrorMessage('Failed to parse the generated plan.');
                            console.error(e);
                        }
                    } else {
                        vscode.window.showErrorMessage('No output file found. Check the agent logs.');
                    }
                    resolve();
                });
            });
        });
    });

    context.subscriptions.push(disposable);
}

function generateMarkdownFile(planData: any, cwd: string) {
    const mdPath = path.join(cwd, 'PRIORITY_ROADMAP.md');
    let content = `# 🏗️ Priority Roadmap: ${planData.problem.title}\n\n`;
    content += `> **AI-Generated Plan** | Priority Architect Agent\n\n`;
    content += `## 📋 Execution Phases\n\n`;
    for(const phase of planData.phases) {
        content += `### Phase ${phase.phase_number}: ${phase.name} *(${phase.estimated_duration})*\n`;
        content += `> ${phase.description}\n\n`;
        for(const tid of phase.task_ids) {
            const task = planData.tasks.find((t: any) => t.id === tid);
            if(task) {
                const scope = task.scope === 'mvp' ? '🟢 MVP' : '⚪ Full';
                content += `- **${task.id}**: ${task.title} — ${scope} • Effort: \`${task.effort}\`\n`;
            }
        }
        content += '\n';
    }
    content += `## ⚡ AI Execution Prompts\n\n`;
    for(const prompt of planData.prompts) {
        content += `### ${prompt.task_id}: ${prompt.task_title}\n`;
        content += `> Priority Score: **${prompt.priority_score}**\n\n`;
        content += `\`\`\`markdown\n${prompt.prompt}\n\`\`\`\n\n`;
    }
    fs.writeFileSync(mdPath, content, 'utf8');
}

function showWebView(planData: any, context: vscode.ExtensionContext) {
    const panel = vscode.window.createWebviewPanel(
        'priorityArchitect',
        '🏗️ Priority Architect Plan',
        vscode.ViewColumn.Two,
        { enableScripts: true }
    );

    const rankedTasks = [...planData.tasks].sort((a: any, b: any) =>
        (b.priority?.total || 0) - (a.priority?.total || 0)
    );

    const taskRowsHtml = rankedTasks.map((task: any, index: number) => {
        const score = task.priority?.total || 0;
        const isHighScore = score >= 8000;
        const isMedScore = score >= 6000;
        const scoreClass = isHighScore ? 'score-high' : isMedScore ? 'score-med' : 'score-low';
        const scopeBadge = task.scope === 'mvp'
            ? '<span class="badge badge-mvp">MVP</span>'
            : '<span class="badge badge-full">Full</span>';
        return `<tr>
            <td><span class="rank">#${index + 1}</span></td>
            <td><code>${task.id}</code></td>
            <td>${task.title}</td>
            <td class="${scoreClass}">${score.toLocaleString()}</td>
            <td>${scopeBadge}</td>
            <td><span class="effort">${task.effort}</span></td>
        </tr>`;
    }).join('');

    const phasesHtml = planData.phases.map((phase: any) => {
        const taskItems = phase.task_ids.map((tid: string) => {
            const task = planData.tasks.find((t: any) => t.id === tid);
            if (!task) { return ''; }
            const score = task.priority?.total || 0;
            return `<div class="phase-task">
                <span class="task-id">${task.id}</span>
                <span class="task-name">${task.title}</span>
                <span class="task-score">${score.toLocaleString()}</span>
            </div>`;
        }).join('');

        return `<div class="phase-card">
            <div class="phase-header">
                <div class="phase-num">Phase ${phase.phase_number}</div>
                <div class="phase-info">
                    <div class="phase-title">${phase.name}</div>
                    <div class="phase-duration">⏱ ${phase.estimated_duration}</div>
                </div>
            </div>
            <p class="phase-desc">${phase.description}</p>
            <div class="phase-tasks">${taskItems}</div>
        </div>`;
    }).join('');

    const promptsHtml = planData.prompts.map((p: any) => {
        const score = p.priority_score || 0;
        const borderClass = score >= 8000 ? 'prompt-card-high' : score >= 6000 ? 'prompt-card-med' : 'prompt-card-low';
        return `<div class="prompt-card ${borderClass}">
            <div class="prompt-header">
                <div style="flex: 1;">
                    <span class="prompt-id">${p.task_id}</span>
                    <span class="prompt-title">${p.task_title}</span>
                </div>
                <div style="display: flex; align-items: center; gap: 12px;">
                    <span class="prompt-score">Score: ${score.toLocaleString()}</span>
                    <button class="copy-btn" onclick="copyPrompt(this, \`${p.task_id}\`)">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
                        Copy
                    </button>
                </div>
            </div>
            <pre class="prompt-body" id="prompt-${p.task_id}">${p.prompt}</pre>
        </div>`;
    }).join('');

    panel.webview.html = `<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Priority Architect</title>
    <style>
        :root {
            --bg: #0d0f18;
            --surface: #13161f;
            --surface2: #1a1d2e;
            --border: #252840;
            --accent: #6366f1;
            --accent2: #8b5cf6;
            --green: #22c55e;
            --yellow: #eab308;
            --red: #ef4444;
            --text: #e2e8f0;
            --muted: #64748b;
            --radius: 12px;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: 'Segoe UI', system-ui, sans-serif;
            background: var(--bg);
            color: var(--text);
            padding: 24px;
            min-height: 100vh;
        }
        .header {
            background: linear-gradient(135deg, var(--surface), var(--surface2));
            border: 1px solid var(--border);
            border-radius: var(--radius);
            padding: 28px;
            margin-bottom: 28px;
            position: relative;
            overflow: hidden;
        }
        .header::before {
            content: '';
            position: absolute;
            top: 0; left: 0; right: 0;
            height: 3px;
            background: linear-gradient(90deg, var(--accent), var(--accent2), #ec4899);
        }
        .header-badge {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background: rgba(99,102,241,0.15);
            border: 1px solid rgba(99,102,241,0.3);
            border-radius: 20px;
            padding: 4px 12px;
            font-size: 11px;
            color: var(--accent);
            margin-bottom: 12px;
            letter-spacing: 0.5px;
            text-transform: uppercase;
        }
        .header h1 {
            font-size: 26px;
            font-weight: 700;
            background: linear-gradient(135deg, #e2e8f0, var(--accent));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 8px;
        }
        .header-sub { color: var(--muted); font-size: 14px; }
        .section-title {
            font-size: 16px;
            font-weight: 600;
            color: var(--text);
            display: flex;
            align-items: center;
            gap: 8px;
            margin-bottom: 16px;
        }
        .section-title::after {
            content: '';
            flex: 1;
            height: 1px;
            background: var(--border);
        }
        .card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            padding: 20px;
            margin-bottom: 24px;
        }
        /* TABLE */
        table { width: 100%; border-collapse: collapse; }
        thead tr { border-bottom: 2px solid var(--border); }
        th {
            padding: 10px 14px;
            text-align: left;
            font-size: 11px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.8px;
            color: var(--muted);
        }
        td { padding: 12px 14px; font-size: 13px; border-bottom: 1px solid var(--border); }
        tr:last-child td { border-bottom: none; }
        tr:hover td { background: rgba(99,102,241,0.04); }
        .rank {
            background: var(--surface2);
            border-radius: 8px;
            padding: 3px 9px;
            font-size: 12px;
            font-weight: 700;
            color: var(--muted);
        }
        code {
            background: var(--surface2);
            border-radius: 5px;
            padding: 2px 7px;
            font-size: 12px;
            color: var(--accent);
        }
        .score-high { color: var(--green); font-weight: 700; }
        .score-med  { color: var(--yellow); font-weight: 700; }
        .score-low  { color: var(--muted); }
        .badge {
            border-radius: 6px;
            padding: 3px 9px;
            font-size: 11px;
            font-weight: 600;
        }
        .badge-mvp  { background: rgba(34,197,94,0.15); color: var(--green); }
        .badge-full { background: rgba(100,116,139,0.15); color: var(--muted); }
        .effort {
            background: var(--surface2);
            border-radius: 6px;
            padding: 2px 8px;
            font-size: 11px;
            color: var(--muted);
        }
        /* PHASES */
        .phases-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 14px;
            margin-bottom: 24px;
        }
        .phase-card {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: var(--radius);
            padding: 16px;
            transition: border-color 0.2s;
        }
        .phase-card:hover { border-color: var(--accent); }
        .phase-header {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 10px;
        }
        .phase-num {
            background: linear-gradient(135deg, var(--accent), var(--accent2));
            border-radius: 8px;
            padding: 6px 11px;
            font-size: 12px;
            font-weight: 700;
            color: white;
            white-space: nowrap;
        }
        .phase-title { font-weight: 600; font-size: 14px; }
        .phase-duration { font-size: 12px; color: var(--muted); margin-top: 2px; }
        .phase-desc {
            font-size: 13px;
            color: var(--muted);
            margin-bottom: 12px;
            line-height: 1.5;
        }
        .phase-task {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 7px 10px;
            background: var(--surface2);
            border-radius: 8px;
            margin-bottom: 6px;
            font-size: 12px;
        }
        .task-id { color: var(--accent); font-weight: 600; min-width: 40px; }
        .task-name { flex: 1; color: var(--text); }
        .task-score { color: var(--muted); }
        /* PROMPTS */
        .prompt-card {
            background: var(--surface);
            border-radius: var(--radius);
            border-left: 4px solid;
            padding: 18px;
            margin-bottom: 16px;
            position: relative;
        }
        .prompt-card-high { border-color: var(--green); }
        .prompt-card-med  { border-color: var(--yellow); }
        .prompt-card-low  { border-color: var(--border); }
        .prompt-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 12px;
            gap: 16px;
        }
        .prompt-id { color: var(--accent); font-weight: 700; font-size: 12px; margin-right: 8px; }
        .prompt-title { font-weight: 600; font-size: 14px; }
        .prompt-score {
            font-size: 11px;
            color: var(--muted);
            white-space: nowrap;
        }
        .copy-btn {
            background: var(--surface2);
            border: 1px solid var(--border);
            color: var(--text);
            padding: 6px 12px;
            border-radius: 6px;
            font-size: 11px;
            cursor: pointer;
            display: flex;
            align-items: center;
            gap: 6px;
            transition: all 0.2s;
        }
        .copy-btn:hover {
            background: var(--border);
            border-color: var(--accent);
            color: var(--accent);
        }
        .copy-btn.copied {
            background: rgba(34,197,94,0.1);
            border-color: var(--green);
            color: var(--green);
        }
        .prompt-body {
            background: var(--surface2);
            border-radius: 8px;
            padding: 14px;
            font-size: 12px;
            line-height: 1.7;
            color: var(--text);
            white-space: pre-wrap;
            word-break: break-word;
            font-family: 'Fira Code', 'Cascadia Code', monospace;
            max-height: 260px;
            overflow-y: auto;
        }
        .prompt-body::-webkit-scrollbar { width: 5px; }
        .prompt-body::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
        /* ... previous styles ... */
        .stats-row {
            display: flex;
            gap: 12px;
            margin-bottom: 24px;
            flex-wrap: wrap;
        }
        .stat-chip {
            background: var(--surface);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 10px 18px;
            text-align: center;
            flex: 1;
            min-width: 100px;
        }
        .stat-val { font-size: 22px; font-weight: 700; color: var(--text); }
        .stat-label { font-size: 11px; color: var(--muted); margin-top: 2px; text-transform: uppercase; letter-spacing: 0.5px; }
    </style>
</head>
<body>
    <div class="header">
        <div class="header-badge">⚡ AI-Generated Plan</div>
        <h1>${planData.problem.title}</h1>
        <div class="header-sub">${planData.analysis.core_problem || planData.problem.description}</div>
    </div>

    <div class="stats-row">
        <div class="stat-chip">
            <div class="stat-val">${planData.tasks.length}</div>
            <div class="stat-label">Total Tasks</div>
        </div>
        <div class="stat-chip">
            <div class="stat-val">${planData.phases.length}</div>
            <div class="stat-label">Phases</div>
        </div>
        <div class="stat-chip">
            <div class="stat-val">${planData.prompts.length}</div>
            <div class="stat-label">AI Prompts</div>
        </div>
        <div class="stat-chip">
            <div class="stat-val">${Math.round((planData.total_score || 0)).toLocaleString()}</div>
            <div class="stat-label">Total Score</div>
        </div>
    </div>

    <div class="section-title">📊 Task Priority Ranking</div>
    <div class="card" style="padding: 0; overflow: hidden;">
        <table>
            <thead>
                <tr>
                    <th>Rank</th><th>ID</th><th>Task</th>
                    <th>Score</th><th>Scope</th><th>Effort</th>
                </tr>
            </thead>
            <tbody>${taskRowsHtml}</tbody>
        </table>
    </div>

    <div class="section-title">🗺️ Execution Roadmap</div>
    <div class="phases-grid">${phasesHtml}</div>

    <div class="section-title">⚡ AI Execution Prompts</div>
    ${promptsHtml}

    <script>
        function copyPrompt(btn, taskId) {
            const body = document.getElementById('prompt-' + taskId);
            const text = body.innerText;
            
            navigator.clipboard.writeText(text).then(() => {
                const originalContent = btn.innerHTML;
                btn.classList.add('copied');
                btn.innerHTML = \`<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg> Copied!\`;
                
                setTimeout(() => {
                    btn.classList.remove('copied');
                    btn.innerHTML = originalContent;
                }, 2000);
            });
        }
    </script>
</body>
</html>`;
}

export function deactivate() {}
