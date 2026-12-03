"""C++ translation for input literals that infer their types from context."""

import ast
from typing import List, Tuple

from .cpp import Translator as TypedTranslator


class Translator(TypedTranslator):
    def __init__(self):
        super().__init__()
        self.string_type = ""
        self.make_tuple = ""
        self.int_type = "int"
        self.none_type = '""'

    def gen_make_list(self, elem_type, list_literal):
        return "{" + list_literal + "}"

    def gen_make_tuple(self, elems):
        # return self.make_tuple+"("+elems+")"
        return elems

    def translate_pytype(self, ann):
        if ann is None:
            return "{}"
        return super().translate_pytype(ann)

    def gen_literal(self, c: bool | str | int | float | None, flag=False) -> Tuple[str, ast.Name]:
        """Translate a literal expression
        c: is the literal value
        """
        #Literal are the bottom of expr tree
        if type(c) == bool:
            return str(c).lower(), ast.Name("bool")
        if type(c) == str:
            if flag:
                return f"'{c}'".replace("\n","\\n"), ast.Name("str")
            else:
                return f'"{c}"'.replace("\n","\\n"), ast.Name("str")
        if type(c) == int:
            return repr(c), ast.Name("int")
        if type(c) == float:
            # return repr(c) + "f", ast.Name("float")
            return repr(c), ast.Name("float")
        #It appears None occurs for only optional
        return self.none_type, ast.Name("None")

    def gen_type_cast(self, expr, new_type, current_type):
        if self.translate_pytype(new_type) == self.any_type:
            #No casts needed if it is any_type
            return expr
        # return f"({self.translate_pytype(new_type)}){expr}"
        return f"{expr}"

    def gen_list(self, l: List[Tuple[str, ast.Expr]]) -> Tuple[str, ast.List]:
        """Translate a list with elements l
        A list [ x, y, z] translates to vector<?>{ x, y, z }
        """

        if l == [] or l == ():            
           return self.gen_make_list(self.int_type, ""), ast.List([ast.Name("int")])
        
        #Go through all types of list, if they all are different then
        elem_type = l[0][1]
        same_elem_types = True
        for e in l:
            if self.translate_pytype(elem_type) != self.translate_pytype(e[1]) and \
                not self.is_primitive_type(self.translate_pytype(e[1])):
                #Primitive type can be casted to other primitive types but not objects
                same_elem_types = False
        if not same_elem_types:
            #If all types are not same then it probably is any
            elem_type = ast.Name(id="Any")
        list_literal = self.gen_array_literal(", ".join([self.gen_type_cast(e[0], elem_type, e[1]) for e in l]))
        return list_literal, ast.List([l[0][1]])

    def gen_map(self, dict_type, map_literal):
        cpp_type = self.translate_pytype(dict_type)
        # print("++=",map_literal)
        return f"{map_literal}"

    def gen_dict(self, keys: List[Tuple[str, ast.Expr]], values: List[Tuple[str, ast.Expr]]) -> Tuple[str, ast.Dict]:
        """Translate a dictionary with keys and values
        A dictionary { "key1": val1, "key2": val2 } translates to map<?,?>{ ["key1"] = val1, ["key2"] = val2 }
        """
        if keys == [] and values == []:
            dict_type = ast.Dict(ast.Name("int"), ast.Name("int"))
            cpp_type = self.translate_pytype(dict_type)
            return self.gen_map(dict_type, "{}"), dict_type
        
        #Assuming all keys and values have same type
        keys_type = keys[0][1]
        values_type = values[0][1]
        keys = [k[0] for k in keys]
        values = [v[0] for v in values]
        
        dict_type = ast.Dict(keys_type, values_type)
        map_literal = self.gen_map_literal(keys, values)
        return self.gen_map(dict_type, map_literal), dict_type

    def gen_call(self, func: str, args: List[Tuple[str, ast.Expr]]) -> Tuple[str, None]:
        """Translate a function call `func(args)`
        A function call f(x, y, z) translates to f(x, y, z)
        """
        func_name = self.gen_var(func[0])[0]
        return func_name + "(" + ", ".join([self.update_type(args[i], self.args_type[i]) for i in range(len(args))]) + ")", None
