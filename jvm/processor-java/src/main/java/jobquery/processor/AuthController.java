package jobquery.processor;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.time.Instant;
import java.util.HexFormat;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.oauth2.jose.jws.MacAlgorithm;
import org.springframework.security.oauth2.jwt.JwsHeader;
import org.springframework.security.oauth2.jwt.JwtClaimsSet;
import org.springframework.security.oauth2.jwt.JwtEncoder;
import org.springframework.security.oauth2.jwt.JwtEncoderParameters;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

/** Emite o token para o usuário de desenvolvimento (configurado por variável de ambiente). */
@RestController
public class AuthController {
    private static final Logger log = LoggerFactory.getLogger(AuthController.class);

    public record Login(String usuario, String senha) {}

    private final JwtEncoder encoder;
    private final String usuario;
    private final byte[] senha;
    private final long validadeSegundos;

    public AuthController(JwtEncoder encoder,
                          @Value("${jobquery.auth.usuario}") String usuario,
                          @Value("${jobquery.auth.senha:}") String senha,
                          @Value("${jobquery.jwt.validade-segundos}") long validadeSegundos) {
        this.encoder = encoder;
        this.usuario = usuario;
        this.validadeSegundos = validadeSegundos;
        if (senha == null || senha.isBlank()) {
            // Sem senha configurada: gera uma aleatória a cada subida e mostra só no log local.
            byte[] b = new byte[12];
            new SecureRandom().nextBytes(b);
            senha = HexFormat.of().formatHex(b);
            log.warn("JOBQUERY_API_PASSWORD não definida. Senha temporária do usuário '{}': {}", usuario, senha);
        }
        this.senha = senha.getBytes(StandardCharsets.UTF_8);
    }

    @PostMapping("/api/auth/token")
    public ResponseEntity<Map<String, Object>> token(@RequestBody Login login) {
        boolean ok = login != null && login.usuario() != null && login.senha() != null
                && MessageDigest.isEqual(usuario.getBytes(StandardCharsets.UTF_8), login.usuario().getBytes(StandardCharsets.UTF_8))
                && MessageDigest.isEqual(senha, login.senha().getBytes(StandardCharsets.UTF_8));
        if (!ok) {
            return ResponseEntity.status(HttpStatus.UNAUTHORIZED).body(Map.of("erro", "usuário ou senha inválidos"));
        }
        return ResponseEntity.ok(Map.of(
                "access_token", emite(usuario, Instant.now(), validadeSegundos),
                "token_type", "Bearer",
                "expires_in", validadeSegundos));
    }

    String emite(String sujeito, Instant emitidoEm, long validade) {
        JwtClaimsSet claims = JwtClaimsSet.builder()
                .issuer("jobquery")
                .subject(sujeito)
                .issuedAt(emitidoEm)
                .expiresAt(emitidoEm.plusSeconds(validade))
                .build();
        JwsHeader header = JwsHeader.with(MacAlgorithm.HS256).build();
        return encoder.encode(JwtEncoderParameters.from(header, claims)).getTokenValue();
    }
}
