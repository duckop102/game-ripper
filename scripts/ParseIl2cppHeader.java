// Parse Il2CppInspectorRedux's il2cpp-types.h into the program's data types (headless "File > Parse C Source", -D_GHIDRA_).
// Args: <il2cpp-types.h>
//@category game-ripper
import ghidra.app.script.GhidraScript;
import ghidra.app.util.cparser.C.CParserUtils;
import ghidra.program.model.data.DataTypeManager;

public class ParseIl2cppHeader extends GhidraScript {
	public void run() throws Exception {
		String h = getScriptArgs()[0];
		if (getDataTypes("Il2CppObject").length > 0) { println("ParseIl2cppHeader: types already present"); return; }
		long t = System.currentTimeMillis();
		CParserUtils.CParseResults r = CParserUtils.parseHeaderFiles(new DataTypeManager[0], new String[] { h },
			new String[0], new String[] { "-D_GHIDRA_" }, currentProgram.getDataTypeManager(), monitor);
		println("ParseIl2cppHeader: success=" + r.successful() + " in " + (System.currentTimeMillis() - t) / 1000 + " s, types="
			+ currentProgram.getDataTypeManager().getDataTypeCount(true));
		if (!r.successful()) println(r.cParseMessages());
	}
}
