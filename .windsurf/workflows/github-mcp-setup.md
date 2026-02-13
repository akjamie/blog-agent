---
description: How to configure GitHub MCP for this workspace
---

# GitHub MCP Configuration

## Prerequisites
- GitHub Personal Access Token with appropriate permissions
- Node.js installed (for MCP server)

## Setup Steps

1. **Install GitHub MCP Server**
   ```bash
   npm install -g @modelcontextprotocol/server-github
   ```

2. **Create MCP Configuration**
   - Add to your IDE's MCP configuration (usually in settings or config file)
   - Configure with your GitHub token

3. **Configuration Example**
   ```json
   {
     "mcpServers": {
       "github": {
         "command": "npx",
         "args": ["@modelcontextprotocol/server-github"],
         "env": {
           "GITHUB_PERSONAL_ACCESS_TOKEN": "your_token_here"
         }
       }
     }
   }
   ```

4. **Restart your IDE** to load the MCP server

5. **Verify Connection**
   - The GitHub MCP server should now be available
   - You can interact with GitHub repositories, issues, PRs, etc.

## Required Permissions
Your GitHub token should have permissions for:
- Repository access (read/write as needed)
- Issues and pull requests
- Contents (if you need to manipulate files)

## Common Use Cases
- Creating and managing issues
- Reviewing pull requests
- Managing repository contents
- Automating GitHub workflows
