# Entradas: série diária local do SIM, PM10_lag01, PM25_lag01, temperatura, umidade,
# tempo e dia_semana. Argumentos opcionais: caminho do CSV e diretório dos agregados.
# Saídas: ajuste dos modelos, validação por ano e diagnóstico da base dos GAMs.
args <- commandArgs(trailingOnly = TRUE)
root <- Sys.getenv("CONGONHAS_ROOT", "E:/projeto")
folder <- file.path(root, "output/16_revisao_pos_banca/avaliacao_sanitaria/serie_temporal_2018_2025")
input <- if (length(args) > 0) args[1] else file.path(folder, "serie_diaria_APENAS_LOCAL.csv")
output <- if (length(args) > 1) args[2] else folder
dir.create(output, recursive = TRUE, showWarnings = FALSE)
library(mgcv)
library(MASS)
library(splines)

# Amostra comum e modelos candidatos
source <- read.csv(input, na.strings = c("", "NA"), fileEncoding = "UTF-8")
source$data <- as.Date(source$data)
source$ano <- as.integer(format(source$data, "%Y"))
source$anos <- source$tempo / 365.25
source$ciclo <- source$anos %% 1
source$dia_semana <- factor(source$dia_semana)
for (k in 1:2) {
  source[[paste0("seno", k)]] <- sin(2*pi*k*source$anos)
  source[[paste0("cosseno", k)]] <- cos(2*pi*k*source$anos)
}
years <- sort(unique(source$ano))
stopifnot(!anyDuplicated(source$data), length(years) >= 4L,
          identical(years, seq.int(min(years), max(years))))
test_years <- years[years >= 2022L]
fixed <- nao_externas ~ expo + anos + seno1 + cosseno1 + seno2 + cosseno2 +
  dia_semana + ns(temperatura, df=4) + ns(umidade, df=3)
smooth <- nao_externas ~ expo + anos + dia_semana + s(ciclo, bs="cc", k=8) +
  s(temperatura, bs="cr", k=5) + s(umidade, bs="cr", k=4)
fitters <- list(
  GLM_Poisson = function(d) glm(fixed, data=d, family=poisson()),
  GLM_BinomialNegativa = function(d) glm.nb(fixed, data=d, control=glm.control(maxit=100)),
  GAM_Poisson = function(d) gam(smooth, data=d, family=poisson(),
                                knots=list(ciclo=c(0,1)), method="REML"),
  GAM_BinomialNegativa = function(d) gam(smooth, data=d, family=nb(),
                                         knots=list(ciclo=c(0,1)), method="REML")
)

# Convergência, dispersão e escores no ano reservado
fitter <- function(data, name) {
  notes <- character()
  fit <- withCallingHandlers(tryCatch(fitters[[name]](data), error=function(e) {
    notes <<- c(notes, conditionMessage(e))
    NULL
  }), warning=function(w) {
    notes <<- c(notes, conditionMessage(w))
    invokeRestart("muffleWarning")
  })
  converged <- !is.null(fit) && isTRUE(fit$converged) &&
    (is.null(fit$outer.info$conv) || identical(fit$outer.info$conv, "full convergence"))
  theta <- if (is.null(fit)) NA_real_ else if (inherits(fit,"negbin")) fit$theta else
    if (identical(name,"GAM_BinomialNegativa")) fit$family$getTheta(TRUE) else Inf
  alpha <- 1/theta
  stable <- converged && !any(grepl("limit|converg|failed|non-finite",notes,ignore.case=TRUE))
  list(fit=fit, alpha=alpha, stable=stable, warnings=paste(unique(notes),collapse=" | "))
}

score <- function(y, mu) {
  positive <- y > 0
  term <- numeric(length(y))
  term[positive] <- y[positive]*log(y[positive]/mu[positive])
  c(deviance=2*mean(term-y+mu),mae=mean(abs(y-mu)),bias=mean(mu-y))
}

monthly_block <- function(data, mean_value, poll, model, phase, stable) {
  part <- data.frame(mes=format(data$data, "%Y-%m"), observado=data$nao_externas,
                     estimado=mean_value, dias=1L)
  monthly <- aggregate(cbind(observado,estimado,dias) ~ mes, data=part, FUN=sum)
  monthly <- monthly[monthly$dias>=15L,]
  monthly$observado <- monthly$observado/monthly$dias
  monthly$estimado <- monthly$estimado/monthly$dias
  data.frame(poluente=poll, modelo=model, fase=phase, estavel=stable, monthly)
}

fits <- list()
monthly <- list()
checks <- list()
validation <- list()
for (poll in c("PM10", "PM25")) {
  data <- source
  data$expo <- data[[paste0(poll,"_lag01")]]/10
  data <- data[complete.cases(data[c("nao_externas","expo","temperatura","umidade","dia_semana")]),]
  stopifnot(nrow(data)>0, all(test_years %in% data$ano))
  for (name in names(fitters)) {
    full <- fitter(data,name)
    m <- full$fit
    if (!is.null(m)) {
      rr <- coef(m)[["expo"]]
      se <- sqrt(vcov(m)["expo","expo"])
      mean_value <- fitted(m)
      monthly[[length(monthly)+1L]] <- monthly_block(data,mean_value,poll,name,"ajuste",full$stable)
      poisson_phi <- sum((data$nao_externas-mean_value)^2/mean_value)/df.residual(m)
      p0 <- if (full$alpha>0) dnbinom(0,mu=mean_value,size=1/full$alpha) else exp(-mean_value)
      fits[[length(fits)+1L]] <- data.frame(poluente=poll,modelo=name,dias=nrow(data),
        obitos=sum(data$nao_externas),rr=exp(rr),ic95_inf=exp(rr-1.96*se),ic95_sup=exp(rr+1.96*se),
        aic=AIC(m),alpha=full$alpha,phi_pearson_ref_poisson=poisson_phi,zeros_esperados_pct=100*mean(p0),
        estavel=full$stable,avisos=full$warnings)
      if (inherits(m,"gam") && full$stable) {
        set.seed(1824)
        k <- mgcv::k.check(m, n.rep=300, subsample=4000)
        checks[[length(checks)+1L]] <- data.frame(poluente=poll,modelo=name,termo=rownames(k),
          k_max=k[,1],edf=k[,2],k_index=k[,3],p_sim=k[,4])
      }
    } else {
      fits[[length(fits)+1L]] <- data.frame(poluente=poll,modelo=name,dias=nrow(data),
        obitos=sum(data$nao_externas),rr=NA,ic95_inf=NA,ic95_sup=NA,
        aic=NA,alpha=full$alpha,phi_pearson_ref_poisson=NA,zeros_esperados_pct=NA,
        estavel=FALSE,avisos=full$warnings)
    }
    for (year in test_years) {
      train <- data[data$ano<year,]
      test <- data[data$ano==year,]
      trial <- fitter(train,name)
      values <- c(deviance=NA_real_,mae=NA_real_,bias=NA_real_)
      if (!is.null(trial$fit)) {
        forecast <- predict(trial$fit,newdata=test,type="response")
        stopifnot(length(forecast)==nrow(test), all(is.finite(forecast)), all(forecast>0))
        values <- score(test$nao_externas,forecast)
        monthly[[length(monthly)+1L]] <- monthly_block(test,forecast,poll,name,"validacao",trial$stable)
      }
      validation[[length(validation)+1L]] <- data.frame(poluente=poll,modelo=name,ano_teste=year,
        dias_treino=nrow(train),dias_teste=nrow(test),desvio_poisson=unname(values["deviance"]),
        mae=unname(values["mae"]),vies=unname(values["bias"]),alpha=trial$alpha,
        estavel=trial$stable,avisos=trial$warnings)
    }
  }
}
write.csv(do.call(rbind,fits),file.path(output,"Comparacao_modelos_ajuste.csv"),row.names=FALSE,na="")
write.csv(do.call(rbind,validation),file.path(output,"Comparacao_modelos_validacao.csv"),row.names=FALSE,na="")
write.csv(do.call(rbind,checks),file.path(output,"Comparacao_modelos_GAM_diagnostico.csv"),row.names=FALSE,na="")

write.csv(do.call(rbind,monthly),file.path(output,"Comparacao_modelos_series_mensais.csv"),row.names=FALSE,na="")
