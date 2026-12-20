package jobquery.processor;

import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import java.time.Instant;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.test.context.TestPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

@WebMvcTest(controllers = {ApiController.class, AuthController.class})
@Import(SegurancaConfig.class)
@TestPropertySource(properties = {"jobquery.auth.usuario=teste", "jobquery.auth.senha=senha-de-teste"})
class SegurancaApiTest {

    @Autowired MockMvc mvc;
    @Autowired AuthController auth;
    @MockitoBean PrataRepository repo;
    @MockitoBean ConsumidorVagas consumidor;

    @Test
    void semTokenDa401() throws Exception {
        mvc.perform(get("/api/stats/por-cidade")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/vagas")).andExpect(status().isUnauthorized());
    }

    @Test
    void loginCertoDevolveTokenEComTokenDa200() throws Exception {
        when(repo.porCidade()).thenReturn(List.of(Map.of("cidade", "Vitória", "vagas", 10)));
        String corpo = mvc.perform(post("/api/auth/token").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"usuario\":\"teste\",\"senha\":\"senha-de-teste\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.token_type").value("Bearer"))
                .andReturn().getResponse().getContentAsString();
        String token = corpo.replaceAll(".*\"access_token\":\"([^\"]+)\".*", "$1");
        mvc.perform(get("/api/stats/por-cidade").header("Authorization", "Bearer " + token))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].cidade").value("Vitória"));
    }

    @Test
    void senhaErradaDa401() throws Exception {
        mvc.perform(post("/api/auth/token").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"usuario\":\"teste\",\"senha\":\"errada\"}"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void tokenExpiradoDa401() throws Exception {
        String vencido = auth.emite("teste", Instant.now().minusSeconds(3600), 600);
        mvc.perform(get("/api/vagas").header("Authorization", "Bearer " + vencido))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void tokenAdulteradoDa401() throws Exception {
        String token = auth.emite("teste", Instant.now(), 600);
        String adulterado = token.substring(0, token.length() - 4) + "AAAA";
        mvc.perform(get("/api/vagas").header("Authorization", "Bearer " + adulterado))
                .andExpect(status().isUnauthorized());
    }
}
