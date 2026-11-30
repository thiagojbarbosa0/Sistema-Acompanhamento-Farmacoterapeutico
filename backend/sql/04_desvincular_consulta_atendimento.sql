-- Atualiza bases anteriores, preservando os registros das duas tabelas.
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_attribute
        WHERE attrelid = 'atendimento'::regclass AND attname = 'id_consulta'
          AND NOT attisdropped
    ) THEN
        DROP TRIGGER IF EXISTS trg_consulta_atendimento ON atendimento;
        DROP TRIGGER IF EXISTS trg_alteracao_paciente_consulta ON consulta;
        DROP FUNCTION IF EXISTS validar_paciente_consulta_atendimento();
        DROP FUNCTION IF EXISTS validar_alteracao_paciente_consulta();
        ALTER TABLE atendimento DROP COLUMN id_consulta;
    END IF;
END $$;
