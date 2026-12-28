package jobquery.processor;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import org.junit.jupiter.api.Test;

class ChaveJwtTest {
    private final SegurancaConfig config = new SegurancaConfig();

    @Test
    void semSegredoSorteiaUmaChaveNovaACadaSubida() {
        byte[] a = config.chaveJwt("").getEncoded();
        byte[] b = config.chaveJwt("").getEncoded();
        assertEquals(32, a.length);
        assertFalse(Arrays.equals(a, b));
    }

    @Test
    void segredoConfiguradoEUsadoECurtoERecusado() {
        String segredo = "x".repeat(32);
        assertEquals(segredo, new String(config.chaveJwt(segredo).getEncoded(), StandardCharsets.UTF_8));
        assertThrows(IllegalStateException.class, () -> config.chaveJwt("curto"));
    }

    @Test
    void naoHaSegredoPadraoNoArquivoDeConfiguracao() throws Exception {
        String yml = Files.readString(Path.of("src/main/resources/application.yml"));
        assertEquals(true, yml.contains("${JOBQUERY_JWT_SECRET:}"));
    }
}
