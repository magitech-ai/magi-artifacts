# /// script
# dependencies = ["pyyaml"]
# ///
"""Validate an Agent Skill directory against the agentskills.io specification and .agents protocol."""

import argparse
import os
import re
import sys
import yaml

NAME_REGEX = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

def validate_skill(skill_dir: str) -> bool:
    print(f"[CHECK] Validating skill directory: {skill_dir}")
    skill_md_path = os.path.join(skill_dir, "SKILL.md")
    
    if not os.path.isfile(skill_md_path):
        print(f"[FAIL] Missing required file: {skill_md_path}")
        return False
        
    with open(skill_md_path, encoding="utf-8") as f:
        content = f.read()
        
    if not content.startswith("---"):
        print("[FAIL] SKILL.md missing opening YAML frontmatter '---'")
        return False
        
    parts = content.split("---", 2)
    if len(parts) < 3:
        print("[FAIL] SKILL.md frontmatter improperly closed")
        return False
        
    try:
        frontmatter = yaml.safe_load(parts[1])
    except Exception as err:
        print(f"[FAIL] Invalid YAML in frontmatter: {err}")
        return False
        
    if not isinstance(frontmatter, dict):
        print("[FAIL] Frontmatter must be a YAML dictionary")
        return False
        
    name = frontmatter.get("name")
    if not name or not isinstance(name, str):
        print("[FAIL] Frontmatter missing required 'name' string field")
        return False
        
    if not (1 <= len(name) <= 64):
        print(f"[FAIL] Name length ({len(name)}) must be between 1 and 64 characters")
        return False
        
    if not NAME_REGEX.match(name):
        print(f"[FAIL] Name '{name}' contains invalid characters or hyphens")
        return False
        
    dir_name = os.path.basename(os.path.abspath(skill_dir))
    if name != dir_name:
        print(f"[FAIL] Name '{name}' does not match directory name '{dir_name}'")
        return False
        
    desc = frontmatter.get("description")
    if not desc or not isinstance(desc, str):
        print("[FAIL] Frontmatter missing required 'description' string field")
        return False
        
    if not (1 <= len(desc) <= 1024):
        print(f"[FAIL] Description length ({len(desc)}) must be between 1 and 1024 characters")
        return False
        
    # Check .agents protocol AGENTS.md conventions in references subdirectories if present
    refs_dir = os.path.join(skill_dir, "references")
    if os.path.isdir(refs_dir):
        master_agents_md = os.path.join(refs_dir, "AGENTS.md")
        if not os.path.isfile(master_agents_md):
            print(f"[WARN] references/ directory missing master AGENTS.md index file ({master_agents_md})")
            
        for item in os.listdir(refs_dir):
            sub_path = os.path.join(refs_dir, item)
            if os.path.isdir(sub_path):
                sub_agents_md = os.path.join(sub_path, "AGENTS.md")
                if not os.path.isfile(sub_agents_md):
                    print(f"[WARN] Concept directory 'references/{item}' missing AGENTS.md index file")
                    
    print(f"[OK] Skill '{name}' is 100% valid according to agentskills.io spec and .agents protocol!")
    return True

def main() -> None:
    parser = argparse.ArgumentParser(description="Agent Skill Directory Validator")
    parser.add_argument("--skill-dir", "-d", required=True, help="Path to skill directory")
    args = parser.parse_args()
    
    success = validate_skill(args.skill_dir)
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
