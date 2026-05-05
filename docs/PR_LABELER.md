# PR Labeler for Monorepos

Automatically label pull requests based on which projects are affected. Uses GitHub Actions to detect changed projects and apply labels for better organization and reviewer assignment.

## Features

- ✅ **Automatic labeling**: PRs labeled based on changed projects
- ✅ **Convention-based**: Works with `projects/<name>/` structure
- ✅ **Zero config**: No mapping files needed for new projects
- ✅ **Label creation**: Creates labels automatically for new projects
- ✅ **CODEOWNERS integration**: Works with GitHub's built-in reviewer assignment
- ✅ **Efficient**: Fast detection and minimal API calls

## How It Works

### Workflow Trigger

```yaml
on:
  pull_request:
    types: [opened, synchronize, reopened]
    branches:
      - develop
```

- Triggers when PR is opened, updated, or reopened
- Only runs for PRs targeting `develop` branch
- Skips other branches (main, feature/*, etc.)

### Detection Process

1. **Get changed files**: `git diff --name-only origin/develop...HEAD`
2. **Filter for projects**: Select files matching `projects/<name>/...`
3. **Extract project names**: Get second path component (project name)
4. **Deduplicate**: Remove duplicate project names
5. **Generate labels**: Create `project: <name>` labels

### Example

```
Changed files:
  projects/auth-service/src/auth.py
  projects/auth-service/config.yaml
  projects/payment-service/api/payment.go
  README.md

Detected projects:
  - auth-service
  - payment-service

Labels added:
  - project: auth-service
  - project: payment-service
```

## Label Format

**Name**: `project: <project-name>`
**Color**: `#0366d6` (GitHub blue)
**Description**: `Changes to <project-name> project`

Examples:
- `project: auth-service`
- `project: payment-service`
- `project: user-service`

## Setup

### 1. Enable GitHub Actions

Actions should be enabled by default. Verify in:
- Repository Settings → Actions → General
- Ensure "Allow all actions and reusable workflows" is selected

### 2. Configure CODEOWNERS (Optional)

Create `.github/CODEOWNERS` to automatically request reviews:

```
# Project-specific reviewers
projects/auth-service/* @auth-team @john-doe
projects/payment-service/* @payment-team @jane-smith

# Global reviewers
projects/* @tech-lead @architecture-team
```

**Format**: `<file-pattern> <reviewer-list>`

### 3. Customize Trigger Branch (Optional)

Edit `.github/workflows/pr-labeler.yml`:

```yaml
on:
  pull_request:
    types: [opened, synchronize, reopened]
    branches:
      - develop    # Change this to your target branch
      - main       # Add more branches if needed
```

### 4. Customize Label Color (Optional)

Edit `.github/workflows/pr-labeler.yml`:

```yaml
const labelColor = '0366d6';  // Change to your preferred color
```

Available colors: Any hex color code (e.g., `#ff0000`, `#00ff00`)

## Usage

### Creating a PR

1. Make changes to one or more projects
2. Create PR targeting `develop` branch
3. Action runs automatically
4. Labels appear on PR within seconds

### Example Workflow

```bash
# Create feature branch
git checkout -b feature/add-auth

# Make changes
git commit -am "Add authentication"

# Push and create PR
git push origin feature/add-auth
# Create PR on GitHub → develop branch

# Result: PR automatically labeled with "project: auth-service"
```

### Adding New Projects

**No configuration needed!** Just follow the directory structure:

```bash
mkdir -p projects/new-service/src
# Add files to projects/new-service/
git commit -am "Add new service"
# Create PR → automatically labeled with "project: new-service"
```

## Architecture

### Components

1. **GitHub Action Workflow** (`.github/workflows/pr-labeler.yml`)
   - Orchestrates the labeling process
   - Calls detection script
   - Creates/updates labels via API

2. **Detection Script** (`scripts/detect-projects.sh`)
   - Detects changed files
   - Maps to projects
   - Outputs project list

3. **CODEOWNERS** (`.github/CODEOWNERS`)
   - Maps file patterns to reviewers
   - GitHub-native feature
   - Works independently

### Data Flow

```
PR Event
  ↓
GitHub Action Triggered
  ↓
Checkout Code
  ↓
Run Detection Script
  ↓
Get Project List
  ↓
For Each Project:
  ├─ Create Label (if needed)
  └─ Add Label to PR
  ↓
CODEOWNERS (separate)
  ├─ Reads file patterns
  └─ Requests reviews
```

## Troubleshooting

### Labels Not Appearing

**Check**:
1. Action is enabled: Settings → Actions → General
2. PR targets correct branch (`develop` by default)
3. Workflow ran: Actions tab → PR Labeler workflow
4. Files changed in `projects/` directory

**Debug**:
```bash
# Test detection script locally
./scripts/detect-projects.sh
```

### Reviewers Not Requested

**Check**:
1. CODEOWNERS file exists in `.github/CODEOWNERS`
2. File patterns match changed files
3. Reviewers are repository collaborators
4. CODEOWNERS feature enabled in repository settings

**Test**:
```bash
# Validate CODEOWNERS syntax
# GitHub validates automatically when file is pushed
```

### Permission Errors

**Error**: `Resource not accessible by integration`

**Fix**: Check workflow permissions:
```yaml
permissions:
  contents: read
  pull-requests: write  # Must be write for labeling
```

### Duplicate Labels

**Behavior**: Action doesn't remove labels, only adds them

**This is intentional** - preserves labels added manually

**To reset labels**: Remove all labels, action will re-add them

## Performance

| Metric | Value | Notes |
|--------|-------|-------|
| **Execution time** | 5-15 seconds | Depends on git history size |
| **API calls** | 1-2 per project | Create label (if needed) + add labels |
| **Resource usage** | Minimal | 1 workflow run per PR |
| **Rate limit impact** | Negligible | Well within GitHub limits |

## Advanced Usage

### Multiple Label Categories

Combine with other labelers for comprehensive labeling:

```yaml
# .github/workflows/pr-labeler.yml (this action)
on:
  pull_request:
    branches: [develop]

# .github/workflows/size-labeler.yml (another action)
on:
  pull_request:
    branches: [develop]

# .github/workflows/type-labeler.yml (another action)
on:
  pull_request:
    branches: [develop]
```

**Result**: PR gets multiple labels:
- `project: auth-service` (from this action)
- `size: M` (from size labeler)
- `type: feat` (from type labeler)

### Custom Label Prefix

Change from `project:` to something else:

```yaml
# In workflow, change:
const labelPrefix = 'project:';  // Before
const labelPrefix = 'area:';     // After
const labelPrefix = 'service:';  // After
```

### Branch-Specific Behavior

Different behavior for different branches:

```yaml
on:
  pull_request:
    branches:
      - develop
      - main

jobs:
  label-pr:
    if: github.base_ref == 'develop'
    # Only runs for PRs to develop
```

## Best Practices

### 1. Keep Project Structure Consistent

```
✅ Good:
projects/
  auth-service/
  payment-service/
  user-service/

❌ Bad:
projects/
  auth/
  services/payment/
  user-service/src/
```

### 2. Use Descriptive Project Names

```
✅ Good:
projects/auth-service/
projects/payment-gateway/
projects/user-management/

❌ Bad:
projects/proj-a/
projects/b/
projects/service3/
```

### 3. Configure CODEOWNERS

```
# Specific reviewers for each project
projects/auth-service/* @auth-team @tech-lead-auth
projects/payment-service/* @payment-team @tech-lead-payment

# Fallback for unconfigured projects
projects/* @tech-lead
```

### 4. Monitor Workflow Runs

Check Actions tab regularly:
- Ensure workflows succeed
- Look for failed detections
- Review error logs

### 5. Test Before Merging

1. Create test PR
2. Verify labels appear
3. Check reviewers requested
4. Merge to develop

## Examples

### Single Project PR

```
Title: Add OAuth support

Changes:
  + projects/auth-service/src/oauth.py
  + projects/auth-service/config/oauth.yaml

Labels:
  ✓ project: auth-service

Reviewers:
  ✓ @auth-team (from CODEOWNERS)
```

### Multi-Project PR

```
Title: Integrate auth with payment

Changes:
  + projects/auth-service/src/payment-integration.py
  + projects/payment-service/src/auth-check.py

Labels:
  ✓ project: auth-service
  ✓ project: payment-service

Reviewers:
  ✓ @auth-team
  ✓ @payment-team
```

### Documentation PR

```
Title: Update API documentation

Changes:
  M docs/api.md
  M README.md

Labels:
  (none - no projects changed)

Reviewers:
  ✓ @docs-team (from CODEOWNERS)
```

## FAQ

### Q: Can I manually add labels?

**A**: Yes! Action only adds labels, never removes them. Manual labels persist.

### Q: What if a project has no CODEOWNERS entry?

**A**: No reviewer requested. Configure fallback pattern in CODEOWNERS:
```
projects/* @tech-lead
```

### Q: Can I disable labeling for specific PRs?

**A**: Add `skip-labeler` to PR title or labels. Action will skip (needs customization).

### Q: Does this work with protected branches?

**A**: Yes! Works with any branch, including protected branches.

### Q: Can I customize the label color per project?

**A**: Not currently. All project labels use the same color for consistency.

### Q: What happens if I rename a project?

**A**: Old PRs keep old label, new PRs get new label. Update manually if needed.

### Q: Can I use this with monorepo submodules?

**A**: Yes! Action detects changes in any `projects/` subdirectory.

## Related Tools

- **CODEOWNERS**: https://docs.github.com/en/repositories/managing-your-repositorys-settings-on-github/defining-the-codeowners-for-a-repository
- **GitHub Actions**: https://docs.github.com/en/actions
- **Label color picker**: https://uicolors.app/create

## Support

- **Issues**: Report bugs or request features
- **Discussions**: Ask questions or share ideas
- **Documentation**: See docs/ folder for more guides

## License

MIT
