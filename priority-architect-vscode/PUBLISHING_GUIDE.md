# Publishing Priority Architect VS Code Extension

This guide covers how to package and publish the extension so anyone can download it from the VS Code Marketplace.

## Prerequisites

1. Ensure you have installed the `vsce` packaging tool globally:
   ```bash
   npm install -g @vscode/vsce
   ```
2. You must have a **Microsoft Account**.
3. You must create an **Azure DevOps Organization** and generate a **Personal Access Token (PAT)**.

## Step 1: Create a Publisher Profile

1. Go to the [VS Code Marketplace Management page](https://marketplace.visualstudio.com/manage)
2. Log in with your Microsoft account
3. Click **"Create Publisher"**
4. Give your publisher a unique ID (e.g., `harsh-singh`).
5. Update your `package.json` to include your new publisher ID:
   ```json
   "publisher": "harsh-singh",
   ```

## Step 2: Prepare the Python Backend

Right now, the extension uses `child_process.exec('python main.py ...')`. This works *if* the user has Python and all dependencies (`rich`, `openai`, `pydantic`) installed.

To make the extension universally standalone (so users don't need Python installed):

1. Go to your `priority-architect-agent` folder:
   ```bash
   cd ../priority-architect-agent
   pip install pyinstaller
   pyinstaller --onefile main.py --name priority_architect_backend
   ```
2. This will generate a standalone executable file in the `dist` folder.
3. Move this `dist/priority_architect_backend` file into your `priority-architect-vscode` folder.
4. Update `extension.ts` to execute this standalone binary instead of invoking the `python` command.

## Step 3: Package the Extension

Navigate back to the `priority-architect-vscode` folder and run:
```bash
vsce package
```
*   This command will check your code, compile the TypeScript, and bundle everything into a single `.vsix` file (e.g., `priority-architect-agent-1.0.0.vsix`).

## Step 4: Publish

You can publish via the command line or the web interface.

**Command Line (Using your Azure PAT):**
```bash
vsce publish -p <your_personal_access_token>
```

**Web Interface:**
1. Go to your publisher dashboard at [marketplace.visualstudio.com/manage](https://marketplace.visualstudio.com/manage).
2. Click **New extension > Visual Studio Code**.
3. Upload the `.vsix` file you generated in Step 3.

Within a few minutes, your extension will be live on the VS Code Marketplace and available directly within the Cursor IDE!
