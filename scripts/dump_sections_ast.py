import ast
import json

with open("scripts/build_publication_paper_docx.py", "r", encoding="utf-8") as f:
    tree = ast.parse(f.read())

sections = []
current_sec = "Abstract"
current_paras = []

class Visitor(ast.NodeVisitor):
    def __init__(self):
        self.sections = []
        self.current_sec = "Title & Abstract"
        self.current_paras = []

    def visit_Call(self, node):
        func_name = None
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
        
        if func_name in ["add_h1", "add_title"]:
            if self.current_paras:
                self.sections.append({"section": self.current_sec, "paragraphs": self.current_paras})
                self.current_paras = []
            if node.args and isinstance(node.args[0], ast.Constant):
                self.current_sec = node.args[0].value
        elif func_name == "add_p":
            if node.args:
                arg = node.args[0]
                text = None
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    text = arg.value
                elif isinstance(arg, ast.JoinedStr):
                    # formatted string
                    pass
                if text and len(text.strip().split()) >= 10:
                    self.current_paras.append(text.strip())
        self.generic_visit(node)

v = Visitor()
v.visit(tree)
if v.current_paras:
    v.sections.append({"section": v.current_sec, "paragraphs": v.current_paras})

total_p = sum(len(s["paragraphs"]) for s in v.sections)
print(f"Parsed {len(v.sections)} sections with {total_p} total paragraphs via AST!")

with open("scripts/all_sections_ast.json", "w", encoding="utf-8") as f:
    json.dump(v.sections, f, indent=2, ensure_ascii=False)

for s in v.sections:
    print(f"{s['section']}: {len(s['paragraphs'])} paragraphs")
